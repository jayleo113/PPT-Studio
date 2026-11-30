"""Engineering QA validator for PPTX integrity, bounds, overlap, overflow, fonts, and editability."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import io
import json
from pathlib import Path
from typing import Any

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from engine.layout.grid import check_text_overflow
from engine.pptx.template_manager import audit_editability, emu_to_in


@dataclass
class QAIssue:
    slide: int
    severity: str  # "critical" | "warning"
    category: str
    detail: str


def _boxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float], tol: float = 0.04) -> bool:
    ax0, ay0, aw, ah = a
    bx0, by0, bw, bh = b
    ax1, ay1 = ax0 + aw, ay0 + ah
    bx1, by1 = bx0 + bw, by0 + bh

    ix0 = max(ax0, bx0)
    iy0 = max(ay0, by0)
    ix1 = min(ax1, bx1)
    iy1 = min(ay1, by1)
    if ix1 - ix0 <= tol or iy1 - iy0 <= tol:
        return False

    # Ignore if one box completely contains the other (e.g., background panel enclosing text)
    a_contains_b = ax0 <= bx0 + 0.02 and ay0 <= by0 + 0.02 and ax1 >= bx1 - 0.02 and ay1 >= by1 - 0.02
    b_contains_a = bx0 <= ax0 + 0.02 and by0 <= ay0 + 0.02 and bx1 >= ax1 - 0.02 and by1 >= ay1 - 0.02
    if a_contains_b or b_contains_a:
        return False
    return True


def run_qa(pptx_path: str | Path) -> dict[str, Any]:
    pptx_path = Path(pptx_path)
    issues: list[QAIssue] = []

    try:
        prs = Presentation(str(pptx_path))
    except Exception as exc:
        return {
            "status": "FAILED",
            "pptx": str(pptx_path),
            "critical_count": 1,
            "warning_count": 0,
            "issues": [asdict(QAIssue(0, "critical", "corrupt-file", str(exc)))],
        }

    sw = emu_to_in(prs.slide_width)
    sh = emu_to_in(prs.slide_height)

    for idx, slide in enumerate(prs.slides, start=1):
        foreground_boxes: list[tuple[str, tuple[float, float, float, float]]] = []

        for shape in slide.shapes:
            x = emu_to_in(shape.left)
            y = emu_to_in(shape.top)
            w = emu_to_in(shape.width)
            h = emu_to_in(shape.height)

            # Bounds check
            if x < -0.02 or y < -0.02 or x + w > sw + 0.03 or y + h > sh + 0.03:
                issues.append(
                    QAIssue(
                        slide=idx,
                        severity="critical",
                        category="out-of-bounds",
                        detail=f"Shape '{shape.name}' bounds ({x}, {y}, w={w}, h={h}) exceed slide ({sw}x{sh}).",
                    )
                )

            # Text overflow check
            if shape.has_text_frame:
                txt = shape.text_frame.text.strip()
                if txt:
                    pts = []
                    for p in shape.text_frame.paragraphs:
                        for r in p.runs:
                            if r.font.size:
                                pts.append(r.font.size.pt)
                    font_pt = max(pts) if pts else 14.0
                    overflow, est_h = check_text_overflow(txt, w, h, font_pt)
                    if overflow:
                        issues.append(
                            QAIssue(
                                slide=idx,
                                severity="critical" if est_h > h * 1.2 else "warning",
                                category="text-overflow",
                                detail=f"Text in '{shape.name}' estimated height {est_h:.2f}\" > box height {h:.2f}\" (font {font_pt}pt).",
                            )
                        )
                    foreground_boxes.append((shape.name, (x, y, w, h)))
            elif shape.has_table or shape.has_chart:
                foreground_boxes.append((shape.name, (x, y, w, h)))
            elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    im = Image.open(io.BytesIO(shape.image.blob))
                    pw, ph = im.size
                    if pw < 300 or ph < 200:
                        issues.append(
                            QAIssue(
                                slide=idx,
                                severity="warning",
                                category="low-res-image",
                                detail=f"Image '{shape.name}' is low resolution ({pw}x{ph}px).",
                            )
                        )
                    nat_ar = pw / max(ph, 1)
                    ren_ar = w / max(h, 0.01)
                    if abs(nat_ar - ren_ar) / max(nat_ar, 0.01) > 0.25:
                        issues.append(
                            QAIssue(
                                slide=idx,
                                severity="warning",
                                category="aspect-distortion",
                                detail=f"Image '{shape.name}' aspect ratio distorted (natural {nat_ar:.2f} vs rendered {ren_ar:.2f}).",
                            )
                        )
                except Exception:
                    pass
                foreground_boxes.append((shape.name, (x, y, w, h)))

        # Check visual coverage ratio to catch severely empty/underfilled slides (SlideAudit taxonomy)
        slide_area = sw * sh
        covered_area = sum(b[2] * b[3] for _, b in foreground_boxes)
        coverage_ratio = covered_area / max(slide_area, 1.0)
        if 1 < idx < len(prs.slides) and coverage_ratio < 0.22:
            issues.append(
                QAIssue(
                    slide=idx,
                    severity="warning",
                    category="low-visual-coverage",
                    detail=f"Slide {idx} foreground coverage is only {coverage_ratio:.0%} (< 22%); add visual/chart/structured zones.",
                )
            )

        # Pairwise overlap check among foreground elements
        for i in range(len(foreground_boxes)):
            name_a, box_a = foreground_boxes[i]
            for j in range(i + 1, len(foreground_boxes)):
                name_b, box_b = foreground_boxes[j]
                if _boxes_overlap(box_a, box_b):
                    issues.append(
                        QAIssue(
                            slide=idx,
                            severity="warning",
                            category="overlap",
                            detail=f"'{name_a}' {box_a} overlaps '{name_b}' {box_b}.",
                        )
                    )

    editability = audit_editability(pptx_path)
    if editability["full_slide_image_suspects"]:
        issues.append(
            QAIssue(
                slide=editability["full_slide_image_suspects"][0],
                severity="critical",
                category="non-editable-slide",
                detail=f"Slides {editability['full_slide_image_suspects']} appear to be full-slide images without editable text.",
            )
        )

    critical_count = sum(1 for i in issues if i.severity == "critical")
    warning_count = sum(1 for i in issues if i.severity == "warning")
    status = "PASS" if critical_count == 0 else "FAIL"

    return {
        "status": status,
        "pptx": str(pptx_path),
        "slide_count": len(prs.slides),
        "critical_count": critical_count,
        "warning_count": warning_count,
        "editability": editability,
        "issues": [asdict(i) for i in issues],
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m validators.qa_validator <deck.pptx>")
        raise SystemExit(1)
    print(json.dumps(run_qa(sys.argv[1]), indent=2, ensure_ascii=False))
