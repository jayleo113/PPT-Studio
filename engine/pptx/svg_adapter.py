"""Adapter integrating ppt-master (MIT, hugohe3/ppt-master) SVG-to-DrawingML compiler with hybrid raster fallback."""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from lxml import etree

from engine.pptx.template_manager import patch_east_asian_fonts


def _resolve_ppt_master_converter() -> Path:
    env_path = os.environ.get("PPT_MASTER_CONVERTER")
    if env_path:
        return Path(env_path).expanduser().resolve()
    repo_root = Path(__file__).resolve().parent.parent.parent
    candidates = [
        repo_root / "vendor" / "ppt-master" / "skills" / "ppt-master" / "scripts" / "svg_to_pptx.py",
        repo_root.parent / "oss-eval" / "ppt-master" / "skills" / "ppt-master" / "scripts" / "svg_to_pptx.py",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


PPT_MASTER_CONVERTER = _resolve_ppt_master_converter()

CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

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


def normalize_svg_fonts(svg_dir: Path, ea_fallback: str = "Noto Sans SC") -> int:
    """Replace missing/non-Windows font names in SVGs with verified local fonts."""
    changed = 0
    pattern = re.compile(r'font-family="([^"]+)"')

    def _repl(match: re.Match[str]) -> str:
        raw = match.group(1)
        parts = [p.strip().strip("'\"") for p in raw.split(",") if p.strip()]
        mapped = [SAFE_FONT_REMAP.get(p.lower(), p) for p in parts]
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


def _build_hybrid_svg(svg_file: Path, work_svg_dir: Path) -> bool:
    """Rasterize non-text complex SVG graphics via Chrome @2x while keeping <text> native & editable."""
    if not CHROME_EXE.exists():
        return False

    try:
        parser = etree.XMLParser(remove_comments=False)
        tree = etree.parse(str(svg_file), parser)
        root = tree.getroot()
        svg_ns = "http://www.w3.org/2000/svg"

        # 1. Extract top-level <text> elements so they remain native editable textboxes
        text_nodes = [el for el in list(root) if etree.QName(el).localname == "text"]
        bg_root = etree.fromstring(etree.tostring(root))
        for el in list(bg_root):
            if etree.QName(el).localname == "text":
                bg_root.remove(el)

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
                    str(CHROME_EXE),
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
    if ok:
        patch_east_asian_fonts(out_path, ea_font)
        plan_candidate = Path(narrative_path).resolve() if narrative_path else (project_dir / "narrative_plan.json")
        if plan_candidate.exists():
            from engine.pptx.script_exporter import (
                apply_speaker_notes_to_pptx,
                export_speaker_scripts,
                load_narrative_plan,
            )

            plan = load_narrative_plan(plan_candidate)
            notes_result = apply_speaker_notes_to_pptx(out_path, plan)
            if export_script:
                script_result = export_speaker_scripts(plan, out_path.parent)

    return {
        "status": "ok" if ok else "failed",
        "engine": "ppt-master-svg-to-drawingml",
        "fonts_normalized_files": fonts_normalized,
        "hybrid_slides": hybrid_slides,
        "ea_font_patched": ea_font if ok else None,
        "notes": notes_result,
        "scripts": script_result,
        "out_pptx": str(out_path),
        "stdout_tail": "\n".join(proc.stdout.strip().splitlines()[-8:]),
        "stderr": proc.stderr.strip()[:300],
    }
