"""Speaker notes injection and standalone .md / .docx script exporter for PPT-Studio."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape
import zipfile

from pptx import Presentation


def load_narrative_plan(plan_path: str | Path) -> dict[str, Any]:
    """Load and return parsed narrative_plan.json."""
    return json.loads(Path(plan_path).read_text(encoding="utf-8"))


def _format_slide_note(slide_item: dict[str, Any]) -> str:
    """Format one slide's speaker note text for PowerPoint Speaker Notes pane."""
    parts: list[str] = []
    bridge = slide_item.get("spoken_bridge", "").strip()
    notes = slide_item.get("speaker_notes", "").strip()
    scope = slide_item.get("evidence_with_scope", "").strip()
    dur = slide_item.get("duration_sec")

    if bridge:
        parts.append(f"【衔接过渡】{bridge}")
    if notes:
        parts.append(notes)
    if scope:
        parts.append(f"【数据口径核对】{scope}")
    if dur:
        parts.append(f"【建议用时】约 {dur} 秒")
    return "\n\n".join(parts)


def apply_speaker_notes_to_pptx(pptx_path: str | Path, plan: dict[str, Any]) -> dict[str, Any]:
    """Write narrative_plan speaker notes into every slide of a compiled .pptx."""
    pptx_path = Path(pptx_path)
    prs = Presentation(str(pptx_path))
    plan_slides = plan.get("slides", [])
    written = 0

    for idx, slide in enumerate(prs.slides):
        if idx >= len(plan_slides):
            break
        note_text = _format_slide_note(plan_slides[idx])
        if note_text:
            tf = slide.notes_slide.notes_text_frame
            tf.text = note_text
            written += 1

    prs.save(str(pptx_path))
    return {
        "pptx": str(pptx_path),
        "total_slides": len(prs.slides),
        "plan_slides": len(plan_slides),
        "notes_written": written,
    }


def _docx_paragraph(
    text: str,
    *,
    bold: bool = False,
    size_half_pt: int = 22,
    color: str = "1C1917",
    space_before: int = 40,
    space_after: int = 100,
    shading: str | None = None,
) -> str:
    """Build one OOXML <w:p> element."""
    ppr_parts = [f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="320" w:lineRule="auto"/>']
    if shading:
        ppr_parts.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading}"/>')
    rpr_parts = [
        '<w:rFonts w:ascii="Microsoft YaHei" w:eastAsia="Microsoft YaHei" w:hAnsi="Microsoft YaHei"/>',
        f'<w:color w:val="{color}"/>',
        f'<w:sz w:val="{size_half_pt}"/>',
        f'<w:szCs w:val="{size_half_pt}"/>',
    ]
    if bold:
        rpr_parts.append("<w:b/>")

    return (
        "<w:p>"
        f"<w:pPr>{''.join(ppr_parts)}</w:pPr>"
        "<w:r>"
        f"<w:rPr>{''.join(rpr_parts)}</w:rPr>"
        f'<w:t xml:space="preserve">{escape(text)}</w:t>'
        "</w:r>"
        "</w:p>"
    )


def _write_minimal_docx(paragraphs_xml: list[str], out_docx: Path) -> None:
    """Write a valid standalone OOXML .docx archive using stdlib zipfile."""
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

    rels_root = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        + "".join(paragraphs_xml)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr>'
        "</w:body></w:document>"
    )

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels_root)
        zf.writestr("word/document.xml", document_xml)


def export_speaker_scripts(
    plan: dict[str, Any],
    out_dir: str | Path,
    md_filename: str = "speaker_script.md",
    docx_filename: str = "speaker_script.docx",
) -> dict[str, str]:
    """Export standalone Markdown and Word (.docx) speaker scripts from narrative_plan."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    title = plan.get("deck_title", "演示讲稿")
    thesis = plan.get("core_thesis", "")
    audience = plan.get("audience", "")
    slides = plan.get("slides", [])
    total_sec = sum(int(s.get("duration_sec", 0) or 0) for s in slides)
    total_min_str = f"{total_sec // 60} 分 {total_sec % 60} 秒" if total_sec else "未标注"

    md_lines: list[str] = [
        f"# 《{title}》逐字口播讲稿",
        "",
        f"- **汇报主线**：{thesis}",
        f"- **目标受众**：{audience}",
        f"- **总页数**：{len(slides)} 页 ｜ **建议总时长**：{total_min_str}",
        "",
        "---",
        "",
    ]

    docx_paras: list[str] = [
        _docx_paragraph(f"《{title}》逐字口播讲稿", bold=True, size_half_pt=36, color="1C1917", space_before=0, space_after=140),
        _docx_paragraph(f"汇报主线：{thesis}", size_half_pt=20, color="57534E", space_before=0, space_after=60),
        _docx_paragraph(f"总页数：{len(slides)} 页 ｜ 建议总时长：{total_min_str}", size_half_pt=20, color="92400E", space_before=0, space_after=200),
    ]

    for idx, s in enumerate(slides, start=1):
        role = s.get("role", "content")
        claim = s.get("claim", "").strip()
        bridge = s.get("spoken_bridge", "").strip()
        notes = s.get("speaker_notes", "").strip()
        scope = s.get("evidence_with_scope", "").strip()
        dur = s.get("duration_sec", "")
        dur_tag = f"（约 {dur} 秒）" if dur else ""

        header = f"第 {idx:02d} 页 [{role}]：{claim} {dur_tag}".strip()
        md_lines.append(f"## {header}")
        md_lines.append("")
        if bridge:
            md_lines.append(f"> **翻页衔接**：{bridge}")
            md_lines.append("")
        if notes:
            md_lines.append(notes)
            md_lines.append("")
        if scope:
            md_lines.append(f"- **数据口径备查（防被提问卡壳）**：{scope}")
            md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

        docx_paras.append(_docx_paragraph(header, bold=True, size_half_pt=25, color="92400E", space_before=180, space_after=80, shading="F7F5F0"))
        if bridge:
            docx_paras.append(_docx_paragraph(f"【翻页衔接】{bridge}", bold=True, size_half_pt=21, color="57534E", space_before=20, space_after=60))
        if notes:
            for para in notes.splitlines():
                if para.strip():
                    docx_paras.append(_docx_paragraph(para.strip(), size_half_pt=22, color="1C1917", space_before=20, space_after=90))
        if scope:
            docx_paras.append(_docx_paragraph(f"【数据口径备查】{scope}", size_half_pt=19, color="57534E", space_before=20, space_after=120, shading="EFECE6"))

    md_path = out_dir / md_filename
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    docx_path = out_dir / docx_filename
    _write_minimal_docx(docx_paras, docx_path)

    return {
        "markdown": str(md_path),
        "docx": str(docx_path),
        "total_duration_sec": str(total_sec),
    }
