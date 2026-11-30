"""Anti-AI-Aesthetic detector for PPT-Studio decks."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE


AI_CLICHE_HEX = {
    "6366F1", "8B5CF6", "A855F7", "7C3AED", "4F46E5", "9333EA",
}


@dataclass
class AntiAiFinding:
    slide: int | str
    severity: str  # "high" | "medium" | "low"
    rule: str
    detail: str
    suggestion: str


def _layout_signature(slide: Any) -> str:
    n_text = 0
    n_chart = 0
    n_table = 0
    n_pic = 0
    n_round = 0
    for sh in slide.shapes:
        if sh.has_chart:
            n_chart += 1
        elif sh.has_table:
            n_table += 1
        elif sh.shape_type == 13:  # PICTURE
            n_pic += 1
        elif sh.has_text_frame and sh.text_frame.text.strip():
            n_text += 1
        else:
            try:
                if sh.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
                    n_round += 1
            except Exception:
                pass
    return f"T{n_text}-C{n_chart}-Tb{n_table}-P{n_pic}-R{n_round}"


def analyze_anti_ai(pptx_path: str | Path, spec_path: str | Path | None = None) -> dict[str, Any]:
    prs = Presentation(str(pptx_path))
    findings: list[AntiAiFinding] = []
    signatures: list[str] = []
    word_counts: list[int] = []

    for idx, slide in enumerate(prs.slides, start=1):
        sig = _layout_signature(slide)
        signatures.append(sig)

        round_rects = 0
        total_chars = 0
        bold_chars = 0
        cliche_colors_hit: set[str] = set()

        for sh in slide.shapes:
            try:
                if sh.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
                    round_rects += 1
            except Exception:
                pass

            try:
                if sh.fill.type is not None and sh.fill.fore_color.rgb is not None:
                    hx = str(sh.fill.fore_color.rgb).upper()
                    if hx in AI_CLICHE_HEX:
                        cliche_colors_hit.add("#" + hx)
            except Exception:
                pass

            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        t = r.text.strip()
                        total_chars += len(t)
                        if r.font.bold:
                            bold_chars += len(t)

        word_counts.append(total_chars)

        if round_rects >= 4:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="medium",
                    rule="no-rounded-card-grid",
                    detail=f"Slide {idx} contains {round_rects} rounded rectangles (card-grid cliché).",
                    suggestion="Replace repeated rounded cards with clean typographic columns, hairline rules, or asymmetric splits.",
                )
            )

        if cliche_colors_hit:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="high",
                    rule="no-ai-blue-purple-cliche",
                    detail=f"Detected AI-cliché violet/indigo accent(s): {', '.join(sorted(cliche_colors_hit))}.",
                    suggestion="Use the selected Design System's restrained domain-appropriate palette.",
                )
            )

        if total_chars > 60 and bold_chars / max(total_chars, 1) > 0.55:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="low",
                    rule="excessive-bolding",
                    detail=f"{round(100 * bold_chars / total_chars)}% of text is bolded.",
                    suggestion="Reserve bold weight for headlines, KPI numerals, and key lead-ins.",
                )
            )

    # Check consecutive layout monotony (>= 3 identical signatures in a row)
    streak = 1
    for i in range(1, len(signatures)):
        if signatures[i] == signatures[i - 1]:
            streak += 1
            if streak == 3:
                findings.append(
                    AntiAiFinding(
                        slide=f"{i-1}-{i+1}",
                        severity="medium",
                        rule="layout-monotony",
                        detail=f"3+ consecutive slides share identical layout signature '{signatures[i]}'.",
                        suggestion="Vary composition across slides (e.g., alternate asymmetric split, full-bleed visual, table, and chart).",
                    )
                )
        else:
            streak = 1

    # Check density uniformity across deck (skip cover/closing if short)
    if len(word_counts) >= 5:
        mid = word_counts[1:-1]
        if max(mid) - min(mid) < 25 and max(mid) > 0:
            findings.append(
                AntiAiFinding(
                    slide="deck",
                    severity="low",
                    rule="uniform-density",
                    detail="All middle slides have nearly identical character counts; pacing feels mechanical.",
                    suggestion="Introduce breathing-room statement slides or visual anchors between dense analytical slides.",
                )
            )

    high_cnt = sum(1 for f in findings if f.severity == "high")
    med_cnt = sum(1 for f in findings if f.severity == "medium")
    low_cnt = sum(1 for f in findings if f.severity == "low")
    anti_ai_score = max(0.0, 15.0 - high_cnt * 4.0 - med_cnt * 2.0 - low_cnt * 0.75)

    return {
        "pptx": str(pptx_path),
        "anti_ai_score_out_of_15": round(anti_ai_score, 2),
        "layout_signatures": signatures,
        "char_counts_per_slide": word_counts,
        "findings": [asdict(f) for f in findings],
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m validators.anti_ai_critic <deck.pptx>")
        raise SystemExit(1)
    print(json.dumps(analyze_anti_ai(sys.argv[1]), indent=2, ensure_ascii=False))
