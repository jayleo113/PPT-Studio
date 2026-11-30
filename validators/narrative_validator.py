"""Narrative & on-screen copy validator for PPT-Studio (Phase 3)."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
from pathlib import Path
from typing import Any


UNSUPPORTED_REAL_WORLD_CLAIMS = [
    "实测",
    "已上线",
    "线上灰度验证",
    "线上灰度",
    "精度无损",
    "真实客户上线",
]


@dataclass
class NarrativeIssue:
    slide: int | str
    severity: str  # "critical" | "warning"
    rule: str
    detail: str


def validate_narrative(
    spec_path: str | Path,
    storyboard_path: str | Path | None = None,
    argument_brief_path: str | Path | None = None,
    is_simulated_research: bool = False,
) -> dict[str, Any]:
    spec_path = Path(spec_path)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    slides = spec.get("slides", [])
    issues: list[NarrativeIssue] = []

    if argument_brief_path and Path(argument_brief_path).exists():
        brief = json.loads(Path(argument_brief_path).read_text(encoding="utf-8"))
        for req in ("audience", "core_decision_or_takeaway", "supporting_pillars"):
            if not brief.get(req):
                issues.append(NarrativeIssue("deck", "critical", "missing-argument-brief", f"argument_brief.json missing '{req}'."))
    else:
        issues.append(NarrativeIssue("deck", "warning", "no-argument-brief", "No argument_brief.json found alongside deck_spec.json."))

    titles: list[str] = []
    if storyboard_path and Path(storyboard_path).exists():
        sb = json.loads(Path(storyboard_path).read_text(encoding="utf-8"))
        if len(sb) != len(slides):
            issues.append(NarrativeIssue("deck", "critical", "storyboard-count-mismatch", f"storyboard has {len(sb)} items vs {len(slides)} slides."))
        for item in sb:
            s_num = item.get("slide", "?")
            title = item.get("title", "").strip()
            titles.append(title)
            for field in ("question_answered", "evidence_source", "narrative_role"):
                if not item.get(field):
                    issues.append(NarrativeIssue(s_num, "warning", "incomplete-storyboard", f"Slide {s_num} storyboard missing '{field}'."))
            if len(title) > 36:
                issues.append(NarrativeIssue(s_num, "warning", "title-too-long", f"Slide {s_num} title is {len(title)} chars (>36); tighten for scannability."))
    else:
        issues.append(NarrativeIssue("deck", "warning", "no-storyboard", "No storyboard.json found."))

    # Check slides for notes & unsupported claims in simulated research
    notes_count = 0
    for idx, s in enumerate(slides, start=1):
        if s.get("notes", "").strip():
            notes_count += 1
        all_text = " ".join(
            el.get("text", "") for el in s.get("elements", []) if el.get("type") == "text"
        )
        if is_simulated_research:
            for bad in UNSUPPORTED_REAL_WORLD_CLAIMS:
                if bad in all_text:
                    issues.append(
                        NarrativeIssue(
                            idx,
                            "critical",
                            "unsupported-claim-in-simulated-deck",
                            f"Slide {idx} contains unsupported real-world claim '{bad}' in a simulated benchmark deck.",
                        )
                    )

    if slides and notes_count < max(len(slides) - 2, 1):
        issues.append(
            NarrativeIssue(
                "deck",
                "warning",
                "missing-speaker-notes",
                f"Only {notes_count}/{len(slides)} slides have speaker notes for deeper derivations/background.",
            )
        )

    critical_count = sum(1 for i in issues if i.severity == "critical")
    return {
        "status": "PASS" if critical_count == 0 else "FAIL",
        "slide_count": len(slides),
        "titles": titles,
        "notes_coverage": f"{notes_count}/{len(slides)}",
        "critical_count": critical_count,
        "warning_count": sum(1 for i in issues if i.severity == "warning"),
        "issues": [asdict(i) for i in issues],
    }
