"""Anti-AI-Aesthetic detector for PPT-Studio decks."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from pathlib import Path
import re
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE


AI_CLICHE_HEX = {
    "6366F1", "8B5CF6", "A855F7", "7C3AED", "4F46E5", "9333EA",
}

AI_CLICHE_PHRASES = (
    "赋能",
    "抓手",
    "协同演进",
    "生态闭环",
    "全面推进",
    "深度剖析",
    "全方位",
    "多维度",
    "底层逻辑",
    "顶层设计",
    "组合拳",
)

COLON_LABEL_RE = re.compile(r"^(?:\d{1,2}\s*[·.\s]*)?[\u4e00-\u9fff]{2,6}\s*[:：]\s*\S+")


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
    colon_label_slides: list[int] = []
    slide_area = max(1.0, float(prs.slide_width) * float(prs.slide_height))

    for idx, slide in enumerate(prs.slides, start=1):
        sig = _layout_signature(slide)
        signatures.append(sig)

        round_rects = 0
        sharp_filled_rects = 0
        total_chars = 0
        bold_chars = 0
        has_chart_or_table_or_pic = False
        has_full_bleed_pic = False
        foreground_area = 0.0
        slide_texts: list[str] = []
        headline_candidates: list[str] = []
        cliche_colors_hit: set[str] = set()

        for sh in slide.shapes:
            sh_area = max(0.0, float(getattr(sh, "width", 0) or 0) * float(getattr(sh, "height", 0) or 0))
            is_bg_rect = sh_area >= 0.85 * slide_area

            if sh.has_chart or sh.has_table:
                has_chart_or_table_or_pic = True
            elif sh.shape_type == 13:  # PICTURE
                has_chart_or_table_or_pic = True
                if sh_area >= 0.45 * slide_area:
                    has_full_bleed_pic = True

            try:
                if sh.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
                    round_rects += 1
                elif sh.auto_shape_type == MSO_SHAPE.RECTANGLE and not is_bg_rect and sh_area >= 0.03 * slide_area:
                    if sh.fill.type is not None:
                        sharp_filled_rects += 1
            except Exception:
                pass

            if not is_bg_rect:
                foreground_area += sh_area

            try:
                if sh.fill.type is not None and sh.fill.fore_color.rgb is not None:
                    hx = str(sh.fill.fore_color.rgb).upper()
                    if hx in AI_CLICHE_HEX:
                        cliche_colors_hit.add("#" + hx)
            except Exception:
                pass

            if sh.has_text_frame:
                tf_text = sh.text_frame.text.strip()
                if tf_text:
                    slide_texts.append(tf_text)
                    first_line = tf_text.splitlines()[0].strip()
                    if len(first_line) <= 40:
                        headline_candidates.append(first_line)
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        t = r.text.strip()
                        total_chars += len(t)
                        if r.font.bold:
                            bold_chars += len(t)

        word_counts.append(total_chars)
        joined_text = "\n".join(slide_texts)

        if any(COLON_LABEL_RE.match(line) for line in headline_candidates):
            colon_label_slides.append(idx)

        cliche_hits = [kw for kw in AI_CLICHE_PHRASES if kw in joined_text]
        if cliche_hits:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="medium",
                    rule="ai-cliche-copy-on-slide",
                    detail=f"Slide {idx} contains AI cliché copy: {', '.join(cliche_hits)}.",
                    suggestion="Replace abstract buzzwords with concrete mechanisms, actors, and verbs.",
                )
            )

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

        if sharp_filled_rects >= 3:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="medium",
                    rule="sharp-card-grid-cliche",
                    detail=f"Slide {idx} stacks {sharp_filled_rects} filled sharp rectangle containers.",
                    suggestion="Remove repetitive background card boxes; organize content with whitespace and 1px hairlines.",
                )
            )

        if not has_chart_or_table_or_pic and total_chars > 165:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="medium",
                    rule="wall-of-text",
                    detail=f"Slide {idx} has {total_chars} chars (>165) with no chart, table, or photo.",
                    suggestion="Split dense text or add a concrete visual/chart anchor.",
                )
            )

        if not has_full_bleed_pic and (foreground_area / slide_area) > 0.78:
            findings.append(
                AntiAiFinding(
                    slide=idx,
                    severity="low",
                    rule="low-whitespace-breathing-room",
                    detail=f"Slide {idx} foreground elements cover {round(100 * foreground_area / slide_area)}% (>78%) of canvas.",
                    suggestion="Increase margins and negative space so each slide keeps 35-45% breathing room.",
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

    if len(colon_label_slides) >= 2:
        findings.append(
            AntiAiFinding(
                slide=",".join(str(s) for s in colon_label_slides),
                severity="medium",
                rule="repeated-colon-label-cliche",
                detail=f"Repeated 'XXXX：YYYY' colon-label headings on slides {colon_label_slides}.",
                suggestion="Rewrite headings as direct statements or natural questions.",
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
