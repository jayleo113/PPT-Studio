"""OpenXML template inspection, East Asian font patching, and editability auditing."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from pathlib import Path
import shutil
import zipfile
from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE


A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
NSMAP = {"a": A_NS}


@dataclass
class PlaceholderInfo:
    idx: int
    name: str
    ph_type: str
    x_in: float
    y_in: float
    w_in: float
    h_in: float


@dataclass
class LayoutInfo:
    index: int
    name: str
    placeholders: list[PlaceholderInfo]


def emu_to_in(emu: int | None) -> float:
    return round((emu or 0) / 914400.0, 4)


def inspect_template(pptx_path: str | Path) -> dict:
    """Extract slide dimensions, masters, layouts, placeholders, and theme tokens."""
    pptx_path = Path(pptx_path)
    prs = Presentation(str(pptx_path))

    layouts: list[LayoutInfo] = []
    for idx, layout in enumerate(prs.slide_layouts):
        phs: list[PlaceholderInfo] = []
        for ph in layout.placeholders:
            phs.append(
                PlaceholderInfo(
                    idx=ph.placeholder_format.idx,
                    name=ph.name,
                    ph_type=str(ph.placeholder_format.type),
                    x_in=emu_to_in(ph.left),
                    y_in=emu_to_in(ph.top),
                    w_in=emu_to_in(ph.width),
                    h_in=emu_to_in(ph.height),
                )
            )
        layouts.append(LayoutInfo(index=idx, name=layout.name, placeholders=phs))

    theme_colors: dict[str, str] = {}
    theme_fonts: dict[str, str] = {}
    with zipfile.ZipFile(pptx_path, "r") as zf:
        theme_files = [n for n in zf.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml")]
        if theme_files:
            root = etree.fromstring(zf.read(theme_files[0]))
            clr_scheme = root.find(".//a:clrScheme", namespaces=NSMAP)
            if clr_scheme is not None:
                for child in clr_scheme:
                    tag = etree.QName(child).localname
                    srgb = child.find("a:srgbClr", namespaces=NSMAP)
                    sys_clr = child.find("a:sysClr", namespaces=NSMAP)
                    if srgb is not None and "val" in srgb.attrib:
                        theme_colors[tag] = "#" + srgb.attrib["val"]
                    elif sys_clr is not None and "lastClr" in sys_clr.attrib:
                        theme_colors[tag] = "#" + sys_clr.attrib["lastClr"]
            font_scheme = root.find(".//a:fontScheme", namespaces=NSMAP)
            if font_scheme is not None:
                major = font_scheme.find("a:majorFont/a:latin", namespaces=NSMAP)
                minor = font_scheme.find("a:minorFont/a:latin", namespaces=NSMAP)
                major_ea = font_scheme.find("a:majorFont/a:ea", namespaces=NSMAP)
                minor_ea = font_scheme.find("a:minorFont/a:ea", namespaces=NSMAP)
                if major is not None:
                    theme_fonts["major_latin"] = major.attrib.get("typeface", "")
                if minor is not None:
                    theme_fonts["minor_latin"] = minor.attrib.get("typeface", "")
                if major_ea is not None:
                    theme_fonts["major_ea"] = major_ea.attrib.get("typeface", "")
                if minor_ea is not None:
                    theme_fonts["minor_ea"] = minor_ea.attrib.get("typeface", "")

    return {
        "file": str(pptx_path),
        "slide_width_in": emu_to_in(prs.slide_width),
        "slide_height_in": emu_to_in(prs.slide_height),
        "master_count": len(prs.slide_masters),
        "slide_count": len(prs.slides),
        "theme_colors": theme_colors,
        "theme_fonts": theme_fonts,
        "layouts": [asdict(l) for l in layouts],
    }


CJK_CAPABLE_FONTS = {
    "noto sans sc",
    "noto sans sc thin",
    "noto sans sc light",
    "noto sans sc demilight",
    "noto sans sc medium",
    "noto sans sc black",
    "noto serif sc",
    "microsoft yahei ui",
    "microsoft yahei",
    "source han sans sc",
    "source han serif sc",
}


def patch_east_asian_fonts(pptx_path: str | Path, ea_font: str = "Noto Sans SC") -> Path:
    """Ensure every <a:rPr> and <a:defRPr> has a valid <a:ea> typeface without clobbering explicit CJK fonts."""
    pptx_path = Path(pptx_path)
    tmp_path = pptx_path.with_suffix(".tmp.pptx")

    with zipfile.ZipFile(pptx_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("ppt/slides/slide") and item.filename.endswith(".xml"):
                root = etree.fromstring(data)
                for rpr in root.xpath(".//a:rPr | .//a:defRPr", namespaces=NSMAP):
                    latin = rpr.find("a:latin", namespaces=NSMAP)
                    latin_tf = (latin.get("typeface") or "").strip() if latin is not None else ""
                    ea = rpr.find("a:ea", namespaces=NSMAP)
                    cur_ea = (ea.get("typeface") or "").strip() if ea is not None else ""

                    # Preserve explicit CJK-capable font (e.g., Noto Serif SC) instead of overwriting with sans fallback
                    target_ea = ea_font
                    if latin_tf.lower() in CJK_CAPABLE_FONTS:
                        target_ea = latin_tf
                    elif cur_ea.lower() in CJK_CAPABLE_FONTS:
                        target_ea = cur_ea

                    if ea is None:
                        ea = etree.SubElement(rpr, f"{{{A_NS}}}ea")
                    if not cur_ea or cur_ea.lower() in {"simsun", "宋体", "+mn-ea", "+mj-ea"} or cur_ea != target_ea:
                        ea.set("typeface", target_ea)
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            zout.writestr(item, data)

    shutil.move(str(tmp_path), str(pptx_path))
    return pptx_path


def audit_editability(pptx_path: str | Path) -> dict:
    """Count native editable elements vs rasterized images per slide."""
    prs = Presentation(str(pptx_path))
    summary = {
        "slide_count": len(prs.slides),
        "native_text_boxes": 0,
        "native_tables": 0,
        "native_charts": 0,
        "native_shapes": 0,
        "pictures": 0,
        "full_slide_image_suspects": [],
    }
    slide_area = emu_to_in(prs.slide_width) * emu_to_in(prs.slide_height)

    for idx, slide in enumerate(prs.slides, start=1):
        slide_text_chars = 0
        has_full_image = False
        for shape in slide.shapes:
            if shape.has_table:
                summary["native_tables"] += 1
            elif shape.has_chart:
                summary["native_charts"] += 1
            elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                summary["pictures"] += 1
                area = emu_to_in(shape.width) * emu_to_in(shape.height)
                if area >= slide_area * 0.88:
                    has_full_image = True
            elif shape.has_text_frame:
                summary["native_text_boxes"] += 1
                slide_text_chars += len(shape.text_frame.text.strip())
            else:
                summary["native_shapes"] += 1

        if has_full_image and slide_text_chars < 15:
            summary["full_slide_image_suspects"].append(idx)

    return summary


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: python template_manager.py <inspect|patch-ea|audit> <file.pptx> [ea_font]")
        raise SystemExit(1)
    cmd, target = sys.argv[1], sys.argv[2]
    if cmd == "inspect":
        print(json.dumps(inspect_template(target), indent=2, ensure_ascii=False))
    elif cmd == "patch-ea":
        font = sys.argv[3] if len(sys.argv) > 3 else "Microsoft YaHei UI"
        patch_east_asian_fonts(target, font)
        print(f"Patched East Asian fonts -> {font}")
    elif cmd == "audit":
        print(json.dumps(audit_editability(target), indent=2, ensure_ascii=False))
