"""Adapter integrating ppt-master (MIT, hugohe3/ppt-master) SVG-to-DrawingML compiler with hybrid raster fallback."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any
from lxml import etree

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches

from native_primitives import add_academic_three_line_table, add_styled_native_chart
from styles import get_style
from template_manager import patch_east_asian_fonts


def _resolve_ppt_master_converter() -> Path:
    env_path = os.environ.get("PPT_MASTER_CONVERTER")
    if env_path:
        return Path(env_path).expanduser().resolve()
    scripts_dir = Path(__file__).resolve().parent
    skill_root = scripts_dir.parent
    repo_root = skill_root.parent.parent
    candidates = [
        scripts_dir / "vendor" / "svg_to_pptx.py",
        repo_root / "vendor" / "ppt-master" / "skills" / "ppt-master" / "scripts" / "svg_to_pptx.py",
        repo_root.parent / "oss-eval" / "ppt-master" / "skills" / "ppt-master" / "scripts" / "svg_to_pptx.py",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


PPT_MASTER_CONVERTER = _resolve_ppt_master_converter()

def _find_chromium_browser() -> Path | None:
    """Locate Chrome or Microsoft Edge on Windows for @2x hybrid SVG rasterization."""
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        local_app / "Google" / "Chrome" / "Application" / "chrome.exe",
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        local_app / "Microsoft" / "Edge" / "Application" / "msedge.exe",
    ]
    for cand in candidates:
        if cand and cand.exists():
            return cand
    return None


CHROME_EXE = _find_chromium_browser() or Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

# SVG features that ppt-master's DrawingML converter drops or distorts
COMPLEX_SVG_PATTERN = re.compile(
    r"<(?:filter|feGaussianBlur|feDropShadow|radialGradient|mask|clipPath)\b",
    re.IGNORECASE,
)

# Map common unavailable/macOS/web fonts to verified Windows editorial fonts
SAFE_FONT_REMAP = {
    "sf pro display": "Segoe UI",
    "sf pro text": "Segoe UI",
    "sf pro": "Segoe UI",
    "pingfang sc": "Noto Sans SC",
    "hiragino sans gb": "Noto Sans SC",
    "helvetica neue": "Arial",
    "helvetica": "Arial",
    "inter": "Segoe UI",
    "roboto": "Segoe UI",
    "source han sans": "Noto Sans SC",
    "source han sans sc": "Noto Sans SC",
}


def is_svg_to_pptx_available() -> bool:
    return PPT_MASTER_CONVERTER.exists()


def detect_complex_svg_features(svg_text: str) -> list[str]:
    """Return list of SVG tags that require hybrid rasterization for visual fidelity."""
    return sorted({m.group(0).lstrip("<").lower() for m in COMPLEX_SVG_PATTERN.finditer(svg_text)})


def _has_static_font_file(prefixes: tuple[str, ...]) -> bool:
    font_dirs = [
        Path(r"C:\Windows\Fonts"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts",
    ]
    for d in font_dirs:
        if d.exists():
            for p in d.iterdir():
                if p.name.lower().startswith(prefixes):
                    return True
    return False


def normalize_svg_fonts(svg_dir: Path, ea_fallback: str = "Noto Sans SC") -> int:
    """Replace missing/non-Windows font names in SVGs with verified local fonts."""
    changed = 0
    pattern = re.compile(r'font-family="([^"]+)"')
    has_noto_thin = _has_static_font_file(("notosanssc-thin", "notosanscjksc-thin"))
    has_noto_light = _has_static_font_file(("notosanssc-light", "notosanscjksc-light"))

    def _map_font(name: str) -> str:
        low = name.lower()
        if low == "noto sans sc thin" and not has_noto_thin:
            return "Microsoft YaHei Light"
        if low == "noto sans sc light" and not has_noto_light:
            return "Microsoft YaHei Light"
        return SAFE_FONT_REMAP.get(low, name)

    def _repl(match: re.Match[str]) -> str:
        raw = match.group(1)
        parts = [p.strip().strip("'\"") for p in raw.split(",") if p.strip()]
        mapped = [_map_font(p) for p in parts]
        if ea_fallback not in mapped and not any(
            f in mapped
            for f in (
                "Noto Sans SC",
                "Noto Sans SC Thin",
                "Noto Sans SC Light",
                "Noto Sans SC DemiLight",
                "Noto Sans SC Medium",
                "Noto Sans SC Black",
                "Noto Serif SC",
                "Microsoft YaHei UI",
                "Microsoft YaHei Light",
            )
        ):
            mapped.append(ea_fallback)
        deduped = list(dict.fromkeys(mapped))
        return f'font-family="{", ".join(deduped)}"'

    for svg_file in sorted(svg_dir.glob("*.svg")):
        orig = svg_file.read_text(encoding="utf-8")
        updated = pattern.sub(_repl, orig)
        if updated != orig:
            svg_file.write_text(updated, encoding="utf-8")
            changed += 1
    return changed


def _parse_translate_scale(transform: str | None) -> tuple[float, float, float, float]:
    """Parse simple translate(tx, ty) and scale(sx, sy) from an SVG transform attribute."""
    tx, ty, sx, sy = 0.0, 0.0, 1.0, 1.0
    if not transform:
        return tx, ty, sx, sy
    for m in re.finditer(r"translate\(\s*([+-]?[\d.]+)(?:[\s,]+([+-]?[\d.]+))?\s*\)", transform):
        tx += float(m.group(1))
        if m.group(2) is not None:
            ty += float(m.group(2))
    for m in re.finditer(r"scale\(\s*([+-]?[\d.]+)(?:[\s,]+([+-]?[\d.]+))?\s*\)", transform):
        sx *= float(m.group(1))
        sy *= float(m.group(2)) if m.group(2) is not None else float(m.group(1))
    return tx, ty, sx, sy


def _extract_text_nodes_recursive(
    node: etree._Element,
    acc_tx: float = 0.0,
    acc_ty: float = 0.0,
    acc_sx: float = 1.0,
    acc_sy: float = 1.0,
) -> list[etree._Element]:
    """Recursively extract <text> elements from nested <g> groups with accumulated transforms."""
    extracted: list[etree._Element] = []
    tx, ty, sx, sy = _parse_translate_scale(node.get("transform"))
    cur_tx = acc_tx + tx * acc_sx
    cur_ty = acc_ty + ty * acc_sy
    cur_sx = acc_sx * sx
    cur_sy = acc_sy * sy

    for child in list(node):
        local = etree.QName(child).localname
        if local == "text":
            cloned = etree.fromstring(etree.tostring(child))
            ctx, cty, csx, csy = _parse_translate_scale(cloned.get("transform"))
            final_tx = cur_tx + ctx * cur_sx
            final_ty = cur_ty + cty * cur_sy
            final_sx = cur_sx * csx
            final_sy = cur_sy * csy
            if "transform" in cloned.attrib:
                del cloned.attrib["transform"]
            if cloned.get("x") is not None:
                cloned.set("x", f"{float(cloned.get('x')) * final_sx + final_tx:g}")
            elif final_tx != 0.0:
                cloned.set("x", f"{final_tx:g}")
            if cloned.get("y") is not None:
                cloned.set("y", f"{float(cloned.get('y')) * final_sy + final_ty:g}")
            elif final_ty != 0.0:
                cloned.set("y", f"{final_ty:g}")
            extracted.append(cloned)
        else:
            extracted.extend(_extract_text_nodes_recursive(child, cur_tx, cur_ty, cur_sx, cur_sy))
    return extracted


def _build_hybrid_svg(svg_file: Path, work_svg_dir: Path) -> bool:
    """Rasterize non-text complex SVG graphics via Chrome/Edge @2x while keeping <text> native & editable."""
    browser = _find_chromium_browser()
    if browser is None:
        return False

    try:
        parser = etree.XMLParser(remove_comments=False)
        tree = etree.parse(str(svg_file), parser)
        root = tree.getroot()
        svg_ns = "http://www.w3.org/2000/svg"

        # 1. Recursively extract <text> elements (including inside <g>) so they stay native editable
        text_nodes = _extract_text_nodes_recursive(root)
        bg_root = etree.fromstring(etree.tostring(root))
        for txt_el in list(bg_root.iter(f"{{{svg_ns}}}text")):
            parent = txt_el.getparent()
            if parent is not None:
                parent.remove(txt_el)

        bg_svg = work_svg_dir / f"{svg_file.stem}.__bg.svg"
        bg_png = work_svg_dir / f"{svg_file.stem}.__bg.png"
        # Resolve relative <image href="..."> against original svg_file.parent
        for img_el in bg_root.iter(f"{{{svg_ns}}}image"):
            href = img_el.get("href") or img_el.get("{http://www.w3.org/1999/xlink}href")
            if href and not href.startswith(("http://", "https://", "data:")):
                abs_img = (svg_file.parent / href).resolve()
                if abs_img.exists():
                    img_el.set("href", abs_img.as_uri())

        bg_svg.write_bytes(etree.tostring(bg_root, xml_declaration=True, encoding="utf-8"))

        with tempfile.TemporaryDirectory(prefix="ppt_hybrid_") as ud:
            html_wrapper = work_svg_dir / f"{svg_file.stem}.__bg.html"
            html_wrapper.write_text(
                f'<!DOCTYPE html><html><body style="margin:0;overflow:hidden;background:transparent">'
                f'<img src="{bg_svg.as_uri()}" style="width:100vw;height:100vh;display:block"/></body></html>',
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    str(browser),
                    "--headless=new",
                    "--disable-gpu",
                    f"--user-data-dir={ud}",
                    "--window-size=2560,1440",
                    f"--screenshot={bg_png}",
                    html_wrapper.as_uri(),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            html_wrapper.unlink(missing_ok=True)
            bg_svg.unlink(missing_ok=True)
            if proc.returncode != 0 or not bg_png.exists():
                return False

        # 2. Compose hybrid SVG: high-DPI background image + original native <text> layers
        hybrid_root = etree.Element(f"{{{svg_ns}}}svg", nsmap={None: svg_ns})
        hybrid_root.set("viewBox", "0 0 1280 720")
        hybrid_root.set("width", "1280")
        hybrid_root.set("height", "720")
        img_node = etree.SubElement(hybrid_root, f"{{{svg_ns}}}image")
        img_node.set("href", bg_png.name)
        img_node.set("x", "0")
        img_node.set("y", "0")
        img_node.set("width", "1280")
        img_node.set("height", "720")
        for tn in text_nodes:
            hybrid_root.append(tn)

        (work_svg_dir / svg_file.name).write_bytes(
            etree.tostring(hybrid_root, xml_declaration=True, encoding="utf-8")
        )
        return True
    except Exception:
        return False


def _hex_to_rgb(hex_str: str) -> RGBColor:
    clean = hex_str.lstrip("#")
    return RGBColor(int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def inject_native_chart_slots(
    pptx_path: str | Path,
    svg_dir: Path,
    datasets_by_id: dict[str, dict[str, Any]],
    style_name: str = "kraft-paper",
) -> int:
    """Replace SVG placeholder <rect id='slot_dataset__<ID>__<type>'> with native editable PPTX charts/tables."""
    pptx_path = Path(pptx_path)
    if not svg_dir.exists() or not datasets_by_id or not pptx_path.exists():
        return 0

    t = get_style(style_name)
    svg_ns = "http://www.w3.org/2000/svg"
    slot_re = re.compile(r"^slot_dataset__([A-Za-z0-9_-]+)__([a-z]+)$")
    svg_files = sorted(svg_dir.glob("*.svg"))
    prs = Presentation(str(pptx_path))
    injected = 0

    for idx, svg_file in enumerate(svg_files):
        if idx >= len(prs.slides):
            break
        tree = etree.parse(str(svg_file))
        root = tree.getroot()
        slots: list[tuple[str, str, float, float, float, float]] = []

        for rect_el in root.iter(f"{{{svg_ns}}}rect"):
            rid = rect_el.get("id", "")
            ds_attr = rect_el.get("data-dataset")
            ch_attr = rect_el.get("data-chart")
            ds_id, chart_kind = None, "bar"
            m = slot_re.match(rid)
            if m:
                ds_id, chart_kind = m.group(1), m.group(2)
            elif ds_attr:
                ds_id = ds_attr
                chart_kind = (ch_attr or "bar").lower()
            if ds_id and ds_id in datasets_by_id:
                sx = float(rect_el.get("x", 0))
                sy = float(rect_el.get("y", 0))
                sw = float(rect_el.get("width", 400))
                sh = float(rect_el.get("height", 260))
                slots.append((ds_id, chart_kind, sx, sy, sw, sh))

        if not slots:
            continue

        slide = prs.slides[idx]
        for ds_id, chart_kind, sx, sy, sw, sh in slots:
            left = Inches(sx * 13.3333 / 1280.0)
            top = Inches(sy * 7.5 / 720.0)
            width = Inches(sw * 13.3333 / 1280.0)
            height = Inches(sh * 7.5 / 720.0)

            # Remove matching placeholder rectangle shape if present
            for shape in list(slide.shapes):
                if (
                    abs(shape.left - left) < Inches(0.25)
                    and abs(shape.top - top) < Inches(0.25)
                    and abs(shape.width - width) < Inches(0.35)
                ):
                    sp = shape._element
                    sp.getparent().remove(sp)
                    break

            ds = datasets_by_id[ds_id]
            box_in = (
                sx * 13.3333 / 1280.0,
                sy * 7.5 / 720.0,
                sw * 13.3333 / 1280.0,
                sh * 7.5 / 720.0,
            )

            if chart_kind == "table":
                if ds.get("rows"):
                    table_rows = ds["rows"]
                else:
                    labels = ds.get("labels", [])
                    series = ds.get("series", [])
                    header = [ds.get("x_label", "指标")] + [ser.get("name", f"Series {ci}") for ci, ser in enumerate(series, start=1)]
                    table_rows = [header]
                    for ri, lbl in enumerate(labels):
                        row = [str(lbl)]
                        for ser in series:
                            vals = ser.get("values", [])
                            row.append(str(vals[ri]) if ri < len(vals) else "")
                        table_rows.append(row)
                add_academic_three_line_table(slide, box_in, table_rows, t)
            else:
                add_styled_native_chart(slide, box_in, ds, chart_kind, t)
            injected += 1

    if injected:
        prs.save(str(pptx_path))
    return injected


def compile_svgs_to_pptx(
    project_dir: str | Path,
    svg_subdir: str = "svg",
    out_pptx: str | Path | None = None,
    primary_language: str = "zh-CN",
    ea_font: str = "Noto Sans SC",
    narrative_path: str | Path | None = None,
    export_script: bool = True,
) -> dict:
    """Normalize SVG fonts, apply hybrid fallback for complex filters/gradients, compile to DrawingML PPTX, and patch <a:ea>."""
    if not is_svg_to_pptx_available():
        return {"status": "unavailable", "reason": f"Converter not found at {PPT_MASTER_CONVERTER}"}

    project_dir = Path(project_dir).resolve()
    svg_dir = project_dir / svg_subdir
    fonts_normalized = normalize_svg_fonts(svg_dir, ea_fallback=ea_font) if svg_dir.exists() else 0

    hybrid_slides: list[dict] = []
    compile_subdir = svg_subdir
    staging_dir = project_dir / f"._{svg_subdir}_hybrid"

    if svg_dir.exists():
        complex_map = {}
        for sf in sorted(svg_dir.glob("*.svg")):
            feats = detect_complex_svg_features(sf.read_text(encoding="utf-8"))
            if feats:
                complex_map[sf] = feats

        if complex_map and CHROME_EXE.exists():
            if staging_dir.exists():
                shutil.rmtree(staging_dir, ignore_errors=True)
            staging_dir.mkdir(parents=True, exist_ok=True)
            for sf in sorted(svg_dir.glob("*.svg")):
                if sf in complex_map and _build_hybrid_svg(sf, staging_dir):
                    hybrid_slides.append({"slide": sf.name, "features": complex_map[sf], "mode": "hybrid-2x-bg+native-text"})
                else:
                    shutil.copy2(sf, staging_dir / sf.name)
            compile_subdir = staging_dir.name

    out_path = Path(out_pptx).resolve() if out_pptx else (project_dir / f"{project_dir.name}.pptx")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        try:
            out_path.unlink()
        except PermissionError:
            out_path = out_path.with_name(f"{out_path.stem}_updated{out_path.suffix}")
            if out_path.exists():
                out_path.unlink(missing_ok=True)

    cmd = [
        sys.executable,
        str(PPT_MASTER_CONVERTER),
        str(project_dir),
        "-s", compile_subdir,
        "-o", str(out_path),
        "-f", "ppt169",
        "--primary-language", primary_language,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    finally:
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)

    ok = proc.returncode == 0 and out_path.exists()
    notes_result = None
    script_result = None
    charts_injected = 0
    if ok:
        patch_east_asian_fonts(out_path, ea_font)
        plan_candidate = Path(narrative_path).resolve() if narrative_path else (project_dir / "narrative_plan.json")
        style_for_slots = "kraft-paper"
        if plan_candidate.exists():
            from script_exporter import (
                apply_speaker_notes_to_pptx,
                export_speaker_scripts,
                load_narrative_plan,
            )

            plan = load_narrative_plan(plan_candidate)
            style_for_slots = plan.get("style", "kraft-paper")
            notes_result = apply_speaker_notes_to_pptx(out_path, plan)
            if export_script:
                script_result = export_speaker_scripts(plan, out_path.parent)

        ds_reg_path = project_dir / "dataset_registry.json"
        if ds_reg_path.exists():
            import json as _json

            ds_reg = _json.loads(ds_reg_path.read_text(encoding="utf-8"))
            ds_by_id = {d["dataset_id"]: d for d in ds_reg.get("datasets", []) if "dataset_id" in d}
            charts_injected = inject_native_chart_slots(out_path, svg_dir, ds_by_id, style_name=style_for_slots)

    hybrid_names = {h["slide"]: h["features"] for h in hybrid_slides}
    slides_report: list[dict[str, Any]] = []
    if svg_dir.exists():
        prs_check = Presentation(str(out_path)) if ok and out_path.exists() else None
        for idx, sf in enumerate(sorted(svg_dir.glob("*.svg")), start=1):
            feats = hybrid_names.get(sf.name, [])
            has_native_chart = False
            if prs_check and idx - 1 < len(prs_check.slides):
                has_native_chart = any(sh.has_chart or sh.has_table for sh in prs_check.slides[idx - 1].shapes)
            if has_native_chart:
                mode = "native_chart_injected"
            elif feats:
                mode = "hybrid_2x_bg_plus_native_text"
            else:
                mode = "pure_native_drawingml"
            slides_report.append(
                {
                    "slide_index": idx,
                    "svg": sf.name,
                    "editability_mode": mode,
                    "hybrid_features": feats,
                }
            )

    return {
        "status": "ok" if ok else "failed",
        "engine": "ppt-master-svg-to-drawingml",
        "fonts_normalized_files": fonts_normalized,
        "hybrid_slides": hybrid_slides,
        "native_charts_injected": charts_injected,
        "slides_report": slides_report,
        "ea_font_patched": ea_font if ok else None,
        "notes": notes_result,
        "scripts": script_result,
        "out_pptx": str(out_path),
        "stdout_tail": "\n".join(proc.stdout.strip().splitlines()[-8:]),
        "stderr": proc.stderr.strip()[:300],
    }
