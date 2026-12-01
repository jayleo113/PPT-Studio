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


EMPTY_BUZZWORDS = (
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

COLON_LABEL_RE_STR = r"^(?:\d{1,2}\s*[·.\s]*)?[\u4e00-\u9fff]{2,6}\s*[:：]\s*\S+"
ANTITHESIS_RE_STR = r"(?:不是[^。；\n]{1,25}而是|不仅[^。；\n]{1,25}更|与其说[^。；\n]{1,20}不如说)"
MECHANICAL_TRANSITIONS = ("这也解释了", "由此可见", "从这个角度看", "综上所述", "值得注意的是")
GRANDIOSE_ELEVATIONS = ("标志着", "开启了新篇章", "具有深远意义", "注入新动能")


def validate_narrative_plan(plan_path: str | Path) -> dict[str, Any]:
    """Adversarial pre-SVG text audit for Script-First narrative_plan.json."""
    import re

    path = Path(plan_path)
    plan = json.loads(path.read_text(encoding="utf-8"))
    slides = plan.get("slides", [])
    mode = plan.get("mode", "speakable")
    issues: list[NarrativeIssue] = []

    if not plan.get("core_thesis", "").strip():
        issues.append(NarrativeIssue("deck", "critical", "missing-core-thesis", "narrative_plan missing 'core_thesis'."))

    roles = [s.get("role", "content") for s in slides]
    if len(slides) >= 5:
        if "toc" not in roles:
            issues.append(NarrativeIssue("deck", "critical", "missing-toc-slide", "Decks with >=5 slides must include a 'toc' slide."))
        if "transition" not in roles:
            issues.append(NarrativeIssue("deck", "critical", "missing-transition-slide", "Decks with >=5 slides must include 'transition' slides."))

    claims: list[str] = []
    colon_label_slides: list[int] = []
    mech_transition_counts: dict[str, int] = {m: 0 for m in MECHANICAL_TRANSITIONS}
    prev_arch = ""
    colon_re = re.compile(COLON_LABEL_RE_STR)
    antithesis_re = re.compile(ANTITHESIS_RE_STR)
    for idx, s in enumerate(slides, start=1):
        role = s.get("role", "content")
        claim = s.get("claim", "").strip()
        notes = s.get("speaker_notes", "").strip()
        bridge = s.get("spoken_bridge", "").strip()
        reasoning = s.get("reasoning_lines", [])
        scope = s.get("evidence_with_scope", "").strip()
        arch = s.get("layout_archetype", "").strip()
        claims.append(claim)

        if arch:
            if arch == prev_arch:
                issues.append(
                    NarrativeIssue(
                        idx,
                        "warning",
                        "repeated-adjacent-layout-archetype",
                        f"Slide {idx} repeats layout_archetype '{arch}' from previous slide.",
                    )
                )
            prev_arch = arch
        else:
            prev_arch = ""

        if colon_re.match(claim):
            colon_label_slides.append(idx)

        if not claim:
            issues.append(NarrativeIssue(idx, "critical", "missing-claim", f"Slide {idx} missing 'claim'."))
        if not notes:
            issues.append(NarrativeIssue(idx, "critical", "missing-speaker-notes", f"Slide {idx} missing 'speaker_notes'."))

        if role in {"transition", "content"} and not bridge:
            issues.append(NarrativeIssue(idx, "warning", "missing-spoken-bridge", f"Slide {idx} ({role}) missing 'spoken_bridge'."))

        if role == "transition" and len(re.sub(r"[^一-鿿]", "", claim)) <= 5:
            issues.append(NarrativeIssue(idx, "critical", "empty-four-char-transition", f"Slide {idx} transition claim '{claim}' is too abstract; state a concrete thesis or question."))

        if role == "toc":
            chapters = s.get("chapters", [])
            if not chapters:
                issues.append(NarrativeIssue(idx, "critical", "missing-toc-chapters", "TOC slide missing 'chapters'."))
            for ch in chapters:
                ch_title = ch.get("title", "").strip()
                if len(re.sub(r"[^一-鿿]", "", ch_title)) <= 5:
                    issues.append(NarrativeIssue(idx, "critical", "empty-four-char-toc", f"TOC chapter '{ch_title}' is too abstract; state the argument progression."))
                if colon_re.match(ch_title):
                    colon_label_slides.append(idx)

        if mode == "speakable" and role == "content":
            if not reasoning:
                issues.append(NarrativeIssue(idx, "warning", "missing-reasoning-lines", f"Slide {idx} in speakable mode has no 'reasoning_lines'."))
            for line in reasoning:
                if " · " in line:
                    issues.append(NarrativeIssue(idx, "critical", "fragmented-bullet-copy", f"Slide {idx} reasoning line '{line}' uses '·' fragment; write a complete speakable sentence."))

        combined_text = " ".join([claim, notes, scope, *reasoning])
        for bw in EMPTY_BUZZWORDS:
            if bw in combined_text:
                issues.append(NarrativeIssue(idx, "warning", "empty-buzzword", f"Slide {idx} uses buzzword '{bw}'; replace with concrete mechanism."))

        if re.search(r"\d,\d{3}亿", combined_text):
            issues.append(NarrativeIssue(idx, "critical", "unintuitive-cjk-number", f"Slide {idx} formats large Chinese unit with English comma (e.g. '1,087亿'); write '1087 亿' instead."))

        antithesis_hit = antithesis_re.search(" ".join([claim, *reasoning, notes]))
        if antithesis_hit:
            issues.append(
                NarrativeIssue(
                    idx,
                    "warning",
                    "ai-antithesis-cliche",
                    f"Slide {idx} uses negation-parallelism cliché ('{antithesis_hit.group(0)}'); state the mechanism directly.",
                )
            )

        for gd in GRANDIOSE_ELEVATIONS:
            if gd in combined_text:
                issues.append(
                    NarrativeIssue(
                        idx,
                        "warning",
                        "ai-grandiose-elevation",
                        f"Slide {idx} ends/elevates with grandiose cliché '{gd}'; let the facts stand on their own.",
                    )
                )

        for mt in MECHANICAL_TRANSITIONS:
            if mt in notes or mt in bridge:
                mech_transition_counts[mt] += 1

    for mt, cnt in mech_transition_counts.items():
        if cnt >= 2:
            issues.append(
                NarrativeIssue(
                    "deck",
                    "warning",
                    "ai-mechanical-transition",
                    f"Mechanical transition phrase '{mt}' repeats {cnt} times across slides; vary natural spoken transitions.",
                )
            )

    if len(colon_label_slides) >= 2:
        issues.append(
            NarrativeIssue(
                "deck",
                "critical",
                "repeated-colon-label-cliche",
                f"Repeated 'XXXX：YYYY' colon-label titles detected on slides {colon_label_slides}; use direct claims or questions.",
            )
        )

    critical_count = sum(1 for i in issues if i.severity == "critical")
    pacing_fit = None
    target_min = plan.get("target_duration_minutes")
    deck_type = plan.get("deck_type")
    if target_min and deck_type:
        from pacing import PACING_PROFILES, fit_deck_volume

        if deck_type in PACING_PROFILES:
            pacing_fit = fit_deck_volume(deck_type, float(target_min))
            s_lo, s_hi = pacing_fit["total_slides_range"]
            if len(slides) < s_lo or len(slides) > s_hi:
                issues.append(
                    NarrativeIssue(
                        "deck",
                        "warning",
                        "slide-count-pacing-mismatch",
                        f"{len(slides)} slides vs recommended {s_lo}-{s_hi} for {target_min}min {deck_type}.",
                    )
                )
            total_spoken_chars = sum(
                len(re.sub(r"\s+", "", s.get("speaker_notes", ""))) for s in slides
            )
            c_lo, c_hi = pacing_fit["spoken_chars_range"]
            pacing_fit["actual_spoken_chars"] = total_spoken_chars
            if total_spoken_chars < int(c_lo * 0.85) or total_spoken_chars > int(c_hi * 1.15):
                issues.append(
                    NarrativeIssue(
                        "deck",
                        "warning",
                        "spoken-length-pacing-mismatch",
                        f"Actual spoken notes {total_spoken_chars} chars vs target {c_lo}-{c_hi} chars for {target_min}min {deck_type}.",
                    )
                )

    critical_count = sum(1 for i in issues if i.severity == "critical")
    return {
        "status": "PASS" if critical_count == 0 else "FAIL",
        "mode": mode,
        "slide_count": len(slides),
        "pacing_fit": pacing_fit,
        "claims": claims,
        "critical_count": critical_count,
        "warning_count": sum(1 for i in issues if i.severity == "warning"),
        "issues": [asdict(i) for i in issues],
    }


def validate_asset_manifest(
    manifest_path: str | Path,
    deck_type: str | None = None,
) -> dict[str, Any]:
    """Validate asset_manifest.json and enforce domain asset admission rules (e.g. 0 AI images in political_civic)."""
    path = Path(manifest_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    issues: list[NarrativeIssue] = []

    for asset in data.get("assets", []):
        aid = asset.get("asset_id", "?")
        src_type = asset.get("source_type", "")
        if deck_type == "political_civic" and src_type == "ai_generated":
            issues.append(
                NarrativeIssue(
                    "deck",
                    "critical",
                    "disallowed-ai-generated-asset-in-political-civic",
                    f"Asset '{aid}' uses source_type='ai_generated', which is blocked in political_civic decks.",
                )
            )

    critical_count = sum(1 for i in issues if i.severity == "critical")
    return {
        "status": "PASS" if critical_count == 0 else "FAIL",
        "asset_count": len(data.get("assets", [])),
        "critical_count": critical_count,
        "warning_count": sum(1 for i in issues if i.severity == "warning"),
        "issues": [asdict(i) for i in issues],
    }
