"""Honest rubric scorer: separates deterministic 30-pt audit from external agent 70-pt visual review."""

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

    # Objective deterministic 30-point gate (zero fake subjective defaults)
    anti_ai_score = anti_ai["anti_ai_score_out_of_15"]
    editability_score = 10.0 if not qa.get("editability", {}).get("full_slide_image_suspects") else 0.0
    eng_compat_score = max(0.0, 5.0 - qa["critical_count"] * 2.5 - qa["warning_count"] * 0.5)
    deterministic_total = round(anti_ai_score + editability_score + eng_compat_score, 2)

    if visual_critic_scores is None:
        return {
            "pptx": str(pptx_path),
            "deterministic_score": {
                "score_out_of_30": deterministic_total,
                "anti_ai_15": anti_ai_score,
                "native_editability_10": editability_score,
                "engineering_compat_5": eng_compat_score,
            },
            "visual_review": {
                "status": "pending_agent_visual_review",
                "score_out_of_70": None,
                "required_keys": [
                    "visual_design (0-25)",
                    "narrative_quality (0-20)",
                    "info_efficiency (0-15)",
                    "chart_asset_quality (0-10)",
                ],
            },
            "total_score": None,
            "passed_90_bar": False,
            "disqualified_reasons": disqualified_reasons,
            "qa_summary": {
                "status": qa["status"],
                "critical_count": qa["critical_count"],
                "warning_count": qa["warning_count"],
            },
            "anti_ai_findings": anti_ai["findings"],
            "qa_issues": qa["issues"],
        }

    visual_design = min(25.0, max(0.0, float(visual_critic_scores.get("visual_design", 0.0))))
    narrative_quality = min(20.0, max(0.0, float(visual_critic_scores.get("narrative_quality", 0.0))))
    info_efficiency = min(15.0, max(0.0, float(visual_critic_scores.get("info_efficiency", 0.0))))
    chart_asset_quality = min(10.0, max(0.0, float(visual_critic_scores.get("chart_asset_quality", 0.0))))
    visual_total = round(visual_design + narrative_quality + info_efficiency + chart_asset_quality, 2)
    total = round(deterministic_total + visual_total, 2)

    return {
        "pptx": str(pptx_path),
        "deterministic_score": {
            "score_out_of_30": deterministic_total,
            "anti_ai_15": anti_ai_score,
            "native_editability_10": editability_score,
            "engineering_compat_5": eng_compat_score,
        },
        "visual_review": {
            "status": "completed",
            "score_out_of_70": visual_total,
            "visual_design_25": visual_design,
            "narrative_quality_20": narrative_quality,
            "info_efficiency_15": info_efficiency,
            "chart_asset_quality_10": chart_asset_quality,
        },
        "total_score": total,
        "passed_90_bar": (total >= 90.0) and (len(disqualified_reasons) == 0),
        "disqualified_reasons": disqualified_reasons,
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
