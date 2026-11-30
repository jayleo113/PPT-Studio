"""100-point quality rubric combining QA, Anti-AI Critic, and Visual Critic scores."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from validators.anti_ai_critic import analyze_anti_ai
from validators.qa_validator import run_qa


def score_deck(
    pptx_path: str | Path,
    visual_critic_scores: dict[str, float] | None = None,
) -> dict[str, Any]:
    qa = run_qa(pptx_path)
    anti_ai = analyze_anti_ai(pptx_path)

    # Hard disqualifiers
    disqualified_reasons: list[str] = []
    if qa["status"] == "FAILED":
        disqualified_reasons.append("Corrupt PPTX file")
    if qa.get("editability", {}).get("full_slide_image_suspects"):
        disqualified_reasons.append("Full-slide image non-editable slides detected")
    critical_overflows = [i for i in qa["issues"] if i["severity"] == "critical" and i["category"] == "text-overflow"]
    if critical_overflows:
        disqualified_reasons.append(f"{len(critical_overflows)} critical text overflow(s)")

    # Component scores
    anti_ai_score = anti_ai["anti_ai_score_out_of_15"]
    editability_score = 10.0 if not qa.get("editability", {}).get("full_slide_image_suspects") else 0.0
    eng_compat_score = max(0.0, 5.0 - qa["critical_count"] * 2.5 - qa["warning_count"] * 0.5)

    vc = visual_critic_scores or {}
    visual_design = min(25.0, float(vc.get("visual_design", 22.0)))
    narrative_quality = min(20.0, float(vc.get("narrative_quality", 18.0)))
    info_efficiency = min(15.0, float(vc.get("info_efficiency", 13.5)))
    chart_asset_quality = min(10.0, float(vc.get("chart_asset_quality", 9.0)))

    total = round(
        visual_design
        + narrative_quality
        + info_efficiency
        + anti_ai_score
        + chart_asset_quality
        + editability_score
        + eng_compat_score,
        2,
    )

    return {
        "pptx": str(pptx_path),
        "total_score": total,
        "passed_90_bar": (total >= 90.0) and (len(disqualified_reasons) == 0),
        "disqualified_reasons": disqualified_reasons,
        "breakdown": {
            "visual_design_25": visual_design,
            "narrative_quality_20": narrative_quality,
            "info_efficiency_15": info_efficiency,
            "anti_ai_15": anti_ai_score,
            "chart_asset_10": chart_asset_quality,
            "native_editability_10": editability_score,
            "engineering_compat_5": eng_compat_score,
        },
        "qa_summary": {
            "status": qa["status"],
            "critical_count": qa["critical_count"],
            "warning_count": qa["warning_count"],
        },
        "anti_ai_findings": anti_ai["findings"],
        "qa_issues": qa["issues"],
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m validators.rubric_scorer <deck.pptx>")
        raise SystemExit(1)
    print(json.dumps(score_deck(sys.argv[1]), indent=2, ensure_ascii=False))
