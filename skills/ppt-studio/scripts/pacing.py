"""Duration-to-volume pacing, slide-count fitting, and sawtooth layout rhythm model."""

from __future__ import annotations

from dataclasses import dataclass


LAYOUT_ARCHETYPES: dict[str, dict] = {
    "hero_statement": {
        "density": "low",
        "whitespace_min": 0.55,
        "max_on_screen_chars": 60,
    },
    "kpi_anchor": {
        "density": "low",
        "whitespace_min": 0.50,
        "max_on_screen_chars": 90,
    },
    "editorial_pullquote": {
        "density": "low",
        "whitespace_min": 0.50,
        "max_on_screen_chars": 110,
    },
    "asymmetric_split_4_8": {
        "density": "medium",
        "whitespace_min": 0.38,
        "max_on_screen_chars": 150,
    },
    "process_flow": {
        "density": "medium",
        "whitespace_min": 0.35,
        "max_on_screen_chars": 155,
    },
    "data_matrix_spread": {
        "density": "high",
        "whitespace_min": 0.30,
        "max_on_screen_chars": 165,
    },
}


@dataclass(frozen=True)
class PacingProfile:
    """Empirical speaking rate and slide dwell time profile per presentation type."""

    deck_type: str
    label: str
    cpm_min: int  # Chinese characters per minute (spoken)
    cpm_max: int
    content_sec_min: int  # Dwell seconds per content slide
    content_sec_max: int
    structural_sec: int  # Average dwell seconds for cover/toc/transition/closing
    buffer_ratio: float  # Effective speaking time ratio (15% reserved for pauses/transitions)
    default_chapters: int


PACING_PROFILES: dict[str, PacingProfile] = {
    "political_civic": PacingProfile(
        deck_type="political_civic",
        label="时政 / 思政 / 党政汇报",
        cpm_min=150,
        cpm_max=180,
        content_sec_min=40,
        content_sec_max=55,
        structural_sec=18,
        buffer_ratio=0.85,
        default_chapters=4,
    ),
    "academic_defense": PacingProfile(
        deck_type="academic_defense",
        label="学术科研 / 毕业答辩",
        cpm_min=160,
        cpm_max=190,
        content_sec_min=50,
        content_sec_max=75,
        structural_sec=16,
        buffer_ratio=0.85,
        default_chapters=4,
    ),
    "business_finance": PacingProfile(
        deck_type="business_finance",
        label="商业战略 / 财经路演",
        cpm_min=180,
        cpm_max=210,
        content_sec_min=35,
        content_sec_max=50,
        structural_sec=15,
        buffer_ratio=0.85,
        default_chapters=4,
    ),
    "engineering_data": PacingProfile(
        deck_type="engineering_data",
        label="工程架构 / 数据分析",
        cpm_min=170,
        cpm_max=200,
        content_sec_min=45,
        content_sec_max=65,
        structural_sec=15,
        buffer_ratio=0.85,
        default_chapters=3,
    ),
    "tech_launch": PacingProfile(
        deck_type="tech_launch",
        label="科技产品 / 发布会",
        cpm_min=200,
        cpm_max=230,
        content_sec_min=18,
        content_sec_max=28,
        structural_sec=12,
        buffer_ratio=0.88,
        default_chapters=3,
    ),
}


def plan_slide_rhythm(content_slide_count: int, deck_type: str = "political_civic") -> list[dict]:
    """Generate a sawtooth density & layout archetype plan for content slides.

    Guarantees:
    - Adjacent slides never repeat the same layout_archetype.
    - No two consecutive high-density slides.
    - Every 4 content slides includes at least 1 low-density breathing anchor (>=50% whitespace).
    """
    if content_slide_count <= 0:
        return []

    low_cycle = ["kpi_anchor", "editorial_pullquote", "hero_statement"]
    med_cycle = ["asymmetric_split_4_8", "process_flow"]
    high_arch = "data_matrix_spread"

    # Sawtooth pattern per 4-slide window: medium -> high -> low (breather) -> medium
    # For tech_launch, favor more low/medium breathers
    if deck_type == "tech_launch":
        pattern = ["low", "medium", "low", "high"]
    else:
        pattern = ["medium", "high", "low", "medium"]

    plan: list[dict] = []
    low_i = 0
    med_i = 0
    prev_arch = ""
    prev_density = ""

    for idx in range(content_slide_count):
        target_density = pattern[idx % 4]
        # Guard against consecutive high-density slides
        if prev_density == "high" and target_density == "high":
            target_density = "low"

        if target_density == "low":
            arch = low_cycle[low_i % len(low_cycle)]
            low_i += 1
            if arch == prev_arch:
                arch = low_cycle[low_i % len(low_cycle)]
                low_i += 1
        elif target_density == "high":
            arch = high_arch
            if arch == prev_arch:
                arch = med_cycle[med_i % len(med_cycle)]
                med_i += 1
                target_density = "medium"
        else:
            arch = med_cycle[med_i % len(med_cycle)]
            med_i += 1
            if arch == prev_arch:
                arch = med_cycle[med_i % len(med_cycle)]
                med_i += 1

        meta = LAYOUT_ARCHETYPES[arch]
        plan.append(
            {
                "content_index": idx + 1,
                "layout_archetype": arch,
                "density": meta["density"],
                "whitespace_min": meta["whitespace_min"],
                "max_on_screen_chars": meta["max_on_screen_chars"],
            }
        )
        prev_arch = arch
        prev_density = meta["density"]

    return plan


def fit_deck_volume(deck_type: str, duration_minutes: float) -> dict:
    """Fit recommended slide counts, chapter structure, spoken budget, and sawtooth rhythm."""
    if deck_type not in PACING_PROFILES:
        raise KeyError(f"Unknown deck_type '{deck_type}'. Available: {', '.join(PACING_PROFILES)}")
    if duration_minutes <= 0:
        raise ValueError("duration_minutes must be positive.")

    p = PACING_PROFILES[deck_type]
    total_sec = duration_minutes * 60.0
    effective_sec = total_sec * p.buffer_ratio

    if duration_minutes < 4.5:
        chapters = 2
    elif duration_minutes < 7.0:
        chapters = min(3, p.default_chapters)
    else:
        chapters = p.default_chapters

    include_toc_and_transitions = duration_minutes >= 4.0
    structural_slides = (1 + 1 + chapters + 1) if include_toc_and_transitions else 2
    structural_budget_sec = structural_slides * p.structural_sec

    content_budget_sec = max(60.0, effective_sec - structural_budget_sec)
    content_min = max(2, round(content_budget_sec / p.content_sec_max))
    content_max = max(content_min + 1, round(content_budget_sec / p.content_sec_min))
    content_optimal = round((content_min + content_max) / 2)

    total_min = structural_slides + content_min
    total_max = structural_slides + content_max
    total_optimal = structural_slides + content_optimal

    spoken_chars_min = round(duration_minutes * p.buffer_ratio * p.cpm_min)
    spoken_chars_max = round(duration_minutes * p.buffer_ratio * p.cpm_max)
    spoken_chars_optimal = round((spoken_chars_min + spoken_chars_max) / 2)

    return {
        "deck_type": p.deck_type,
        "label": p.label,
        "duration_minutes": duration_minutes,
        "effective_speaking_minutes": round(duration_minutes * p.buffer_ratio, 1),
        "buffer_ratio": p.buffer_ratio,
        "chapters": chapters,
        "structural_slides": structural_slides,
        "content_slides_range": [content_min, content_max],
        "total_slides_range": [total_min, total_max],
        "recommended_total_slides": total_optimal,
        "spoken_chars_range": [spoken_chars_min, spoken_chars_max],
        "recommended_spoken_chars": spoken_chars_optimal,
        "sec_per_content_slide_range": [p.content_sec_min, p.content_sec_max],
        "recommended_rhythm": plan_slide_rhythm(content_optimal, deck_type),
    }
