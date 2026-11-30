"""Native PPTX template adaptation and single-slide targeted revision."""

from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
from typing import Any

from pptx import Presentation


def _find_layout_by_slots(prs: Presentation, need_body: bool = True) -> Any:
    for layout in prs.slide_layouts:
        phs = list(layout.placeholders)
        if need_body and len(phs) >= 2:
            return layout
        if not need_body and len(phs) >= 1:
            return layout
    return prs.slide_layouts[0]


def adapt_from_template(
    template_pptx: str | Path,
    slides_content: list[dict[str, Any]],
    out_pptx: str | Path,
) -> dict[str, Any]:
    """Populate an existing .pptx template preserving its masters, themes, and placeholders."""
    template_pptx = Path(template_pptx)
    out_pptx = Path(out_pptx)
    out_pptx.parent.mkdir(parents=True, exist_ok=True)

    prs = Presentation(str(template_pptx))
    # Clear existing sample slides if any, keeping masters/layouts intact
    while len(prs.slides) > 0:
        r_id = prs.slides._sldIdLst[0].rId
        prs.part.drop_rel(r_id)
        del prs.slides._sldIdLst[0]

    for item in slides_content:
        has_body = bool(item.get("body"))
        layout = _find_layout_by_slots(prs, need_body=has_body)
        slide = prs.slides.add_slide(layout)
        phs = list(slide.placeholders)
        if phs and item.get("title"):
            phs[0].text = item["title"]
        if len(phs) > 1 and item.get("body"):
            phs[1].text = item["body"]
        if item.get("notes"):
            slide.notes_slide.notes_text_frame.text = item["notes"]

    prs.save(str(out_pptx))
    return {
        "status": "ok",
        "template": str(template_pptx),
        "out_pptx": str(out_pptx),
        "slide_count": len(prs.slides),
        "master_count": len(prs.slide_masters),
    }


def _slide_text_digest(slide: Any) -> str:
    texts = []
    for sh in slide.shapes:
        if sh.has_text_frame:
            texts.append(f"{sh.name}:{sh.text_frame.text}")
    return hashlib.sha256("\n".join(texts).encode("utf-8")).hexdigest()[:16]


def revise_single_slide(
    pptx_path: str | Path,
    slide_index: int,
    updates: dict[str, str],
    out_pptx: str | Path | None = None,
) -> dict[str, Any]:
    """Clone pptx_path and update ONLY slide_index (1-based) by shape_name -> new_text."""
    src = Path(pptx_path)
    dst = Path(out_pptx) if out_pptx else src
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() != dst.resolve():
        shutil.copy2(src, dst)

    prs = Presentation(str(dst))
    if not (1 <= slide_index <= len(prs.slides)):
        raise IndexError(f"slide_index {slide_index} out of range 1..{len(prs.slides)}")

    before_digests = {i + 1: _slide_text_digest(s) for i, s in enumerate(prs.slides)}
    target_slide = prs.slides[slide_index - 1]
    updated_shapes: list[str] = []

    for sh in target_slide.shapes:
        if sh.name in updates and sh.has_text_frame:
            tf = sh.text_frame
            if tf.paragraphs and tf.paragraphs[0].runs:
                tf.paragraphs[0].runs[0].text = updates[sh.name]
                for r in tf.paragraphs[0].runs[1:]:
                    r.text = ""
            else:
                tf.text = updates[sh.name]
            updated_shapes.append(sh.name)

    prs.save(str(dst))

    prs_after = Presentation(str(dst))
    after_digests = {i + 1: _slide_text_digest(s) for i, s in enumerate(prs_after.slides)}
    untouched_preserved = all(
        before_digests[i] == after_digests[i]
        for i in before_digests
        if i != slide_index
    )

    return {
        "status": "ok",
        "pptx": str(dst),
        "revised_slide": slide_index,
        "updated_shapes": updated_shapes,
        "untouched_slides_preserved": untouched_preserved,
    }
