"""Unified design style & color tokens fusing editorial magazine (Style A) and Swiss internationalism (Style B)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StyleTokens:
    name: str
    family: str  # "magazine" | "swiss"
    description: str
    paper: str
    paper_alt: str
    ink: str
    text_body: str
    text_secondary: str
    text_helper: str
    line: str
    line_subtle: str
    accent: str
    accent_display: str
    accent_ink: str
    accent_on: str
    dark_anchor: str
    dark_ink: str
    display_font: str
    body_font: str
    num_font: str
    kicker_font: str


STYLES: dict[str, StyleTokens] = {
    # Style A · 电子杂志 × 电子墨水 (Editorial Magazine)
    "ink-classic": StyleTokens(
        name="ink-classic",
        family="magazine",
        description="墨水经典：暖米纸底 + 纯墨黑，Monocle 杂志感，通用商务与叙事首选",
        paper="#F1EFEA",
        paper_alt="#E7E4DC",
        ink="#0A0A0B",
        text_body="#262626",
        text_secondary="#525252",
        text_helper="#737373",
        line="#D4D0C7",
        line_subtle="#E5E2DA",
        accent="#111111",
        accent_display="#111111",
        accent_ink="#111111",
        accent_on="#F1EFEA",
        dark_anchor="#141413",
        dark_ink="#F1EFEA",
        display_font="Noto Sans SC Black, Noto Sans SC",
        body_font="Noto Sans SC Light, Noto Sans SC",
        num_font="Segoe UI Semibold, Noto Sans SC",
        kicker_font="Segoe UI",
    ),
    "kraft-paper": StyleTokens(
        name="kraft-paper",
        family="magazine",
        description="暖纸赤陶：温润宣纸底 + 浓缩咖啡深褐 + 单一赤陶琥珀锚点",
        paper="#F7F5F0",
        paper_alt="#EFECE6",
        ink="#1C1917",
        text_body="#292524",
        text_secondary="#57534E",
        text_helper="#78716C",
        line="#D6D3CD",
        line_subtle="#E3DFD8",
        accent="#B45309",
        accent_display="#B45309",
        accent_ink="#92400E",
        accent_on="#F7F5F0",
        dark_anchor="#1C1917",
        dark_ink="#F5F2EB",
        display_font="Noto Sans SC Black, Noto Sans SC",
        body_font="Noto Sans SC Light, Noto Sans SC",
        num_font="Segoe UI Semibold, Noto Sans SC",
        kicker_font="Segoe UI",
    ),
    "indigo-porcelain": StyleTokens(
        name="indigo-porcelain",
        family="magazine",
        description="靛蓝瓷：冷静瓷白 + 深靛蓝，适合深度研究、学术与工程文化分享",
        paper="#F1F3F5",
        paper_alt="#E6EAEF",
        ink="#0A1F3D",
        text_body="#1E293B",
        text_secondary="#475569",
        text_helper="#64748B",
        line="#CBD5E1",
        line_subtle="#E2E8F0",
        accent="#315D93",
        accent_display="#1E40AF",
        accent_ink="#1E3A8A",
        accent_on="#F1F3F5",
        dark_anchor="#0A1F3D",
        dark_ink="#F1F3F5",
        display_font="Noto Sans SC Black, Noto Sans SC",
        body_font="Noto Sans SC Light, Noto Sans SC",
        num_font="Segoe UI Semibold, Noto Sans SC",
        kicker_font="Segoe UI",
    ),
    "forest-ink": StyleTokens(
        name="forest-ink",
        family="magazine",
        description="森林墨：象牙底 + 深森林绿，适合能源、可持续、气候与产业观察",
        paper="#F5F1E8",
        paper_alt="#EAE4D7",
        ink="#1A2E1F",
        text_body="#243B2A",
        text_secondary="#4A6050",
        text_helper="#6E8073",
        line="#D2CBB8",
        line_subtle="#E3DDD0",
        accent="#2E6B4F",
        accent_display="#2E6B4F",
        accent_ink="#1E4D37",
        accent_on="#F5F1E8",
        dark_anchor="#1A2E1F",
        dark_ink="#F5F1E8",
        display_font="Noto Sans SC Black, Noto Sans SC",
        body_font="Noto Sans SC Light, Noto Sans SC",
        num_font="Segoe UI Semibold, Noto Sans SC",
        kicker_font="Segoe UI",
    ),
    "dune": StyleTokens(
        name="dune",
        family="magazine",
        description="沙丘：中性沙灰 + 暖赭锚点，适合设计、建筑与高审美私享会",
        paper="#F4F1EA",
        paper_alt="#E8E3D9",
        ink="#23211E",
        text_body="#38342F",
        text_secondary="#635D55",
        text_helper="#857E74",
        line="#D6CFC2",
        line_subtle="#E6E0D6",
        accent="#8C5A3C",
        accent_display="#8C5A3C",
        accent_ink="#6E442B",
        accent_on="#F4F1EA",
        dark_anchor="#23211E",
        dark_ink="#F4F1EA",
        display_font="Noto Sans SC Black, Noto Sans SC",
        body_font="Noto Sans SC Light, Noto Sans SC",
        num_font="Segoe UI Semibold, Noto Sans SC",
        kicker_font="Segoe UI",
    ),
    # Style B · 瑞士国际主义 (Swiss Internationalism: 越大越细、越小越粗 + 单一高饱和锚点)
    "ikb": StyleTokens(
        name="ikb",
        family="swiss",
        description="克莱因蓝 IKB：极净纸白 + 墨黑 + #002FA7 单色锚点，AI/科技/数据汇报首选",
        paper="#FAFAF8",
        paper_alt="#F0F0EE",
        ink="#0A0A0A",
        text_body="#252524",
        text_secondary="#525252",
        text_helper="#737373",
        line="#D4D4D2",
        line_subtle="#E0E0E0",
        accent="#002FA7",
        accent_display="#002FA7",
        accent_ink="#002FA7",
        accent_on="#FFFFFF",
        dark_anchor="#002FA7",
        dark_ink="#FFFFFF",
        display_font="Noto Sans SC Thin, Noto Sans SC Light",
        body_font="Noto Sans SC",
        num_font="Segoe UI Light, Segoe UI",
        kicker_font="Segoe UI Semibold, Segoe UI",
    ),
    "safety-orange": StyleTokens(
        name="safety-orange",
        family="swiss",
        description="安全橙：极净纸白 + 墨黑 + #FF6B35 工业警示锚点（小字自动加深至 #C2410C）",
        paper="#FAFAF8",
        paper_alt="#F0F0EE",
        ink="#0A0A0A",
        text_body="#252524",
        text_secondary="#525252",
        text_helper="#737373",
        line="#D4D4D2",
        line_subtle="#E0E0E0",
        accent="#FF6B35",
        accent_display="#EA580C",
        accent_ink="#C2410C",
        accent_on="#FFFFFF",
        dark_anchor="#0A0A0A",
        dark_ink="#FAFAF8",
        display_font="Noto Sans SC Thin, Noto Sans SC Light",
        body_font="Noto Sans SC",
        num_font="Segoe UI Light, Segoe UI",
        kicker_font="Segoe UI Semibold, Segoe UI",
    ),
    "lemon": StyleTokens(
        name="lemon",
        family="swiss",
        description="柠檬黄：极净纸白 + 墨黑 + #FFD500 活力锚点（小字自动加深至 #7A5F00）",
        paper="#FAFAF8",
        paper_alt="#F0F0EE",
        ink="#0A0A0A",
        text_body="#252524",
        text_secondary="#525252",
        text_helper="#737373",
        line="#D4D4D2",
        line_subtle="#E0E0E0",
        accent="#FFD500",
        accent_display="#CA8A04",
        accent_ink="#7A5F00",
        accent_on="#0A0A0A",
        dark_anchor="#0A0A0A",
        dark_ink="#FAFAF8",
        display_font="Noto Sans SC Thin, Noto Sans SC Light",
        body_font="Noto Sans SC",
        num_font="Segoe UI Light, Segoe UI",
        kicker_font="Segoe UI Semibold, Segoe UI",
    ),
    "lemon-green": StyleTokens(
        name="lemon-green",
        family="swiss",
        description="柠檬绿：极净纸白 + 墨黑 + #C5E803 未来科技锚点（小字自动加深至 #4A6400）",
        paper="#FAFAF8",
        paper_alt="#F0F0EE",
        ink="#0A0A0A",
        text_body="#252524",
        text_secondary="#525252",
        text_helper="#737373",
        line="#D4D4D2",
        line_subtle="#E0E0E0",
        accent="#C5E803",
        accent_display="#65A30D",
        accent_ink="#4A6400",
        accent_on="#0A0A0A",
        dark_anchor="#0A0A0A",
        dark_ink="#FAFAF8",
        display_font="Noto Sans SC Thin, Noto Sans SC Light",
        body_font="Noto Sans SC",
        num_font="Segoe UI Light, Segoe UI",
        kicker_font="Segoe UI Semibold, Segoe UI",
    ),
}


DESIGN_SYSTEM_STYLE_MAP: dict[str, str] = {
    "academic-defense": "indigo-porcelain",
    "apple-minimalism": "ink-classic",
    "corporate-strategy": "ink-classic",
    "custom-reference": "kraft-paper",
    "documentary-narrative": "kraft-paper",
    "editorial-magazine": "kraft-paper",
    "engineering-technical": "ikb",
    "financial-research": "indigo-porcelain",
    "scientific-editorial": "indigo-porcelain",
    "swiss-typography": "ikb",
}


def resolve_style_for_design_system(design_system_id: str | None) -> str:
    """Map a design-systems/*.json ID to its corresponding StyleTokens preset name."""
    if not design_system_id:
        return "kraft-paper"
    key = str(design_system_id).strip().lower()
    if key in STYLES:
        return key
    return DESIGN_SYSTEM_STYLE_MAP.get(key, "kraft-paper")


def get_style(name: str = "kraft-paper") -> StyleTokens:
    if name not in STYLES:
        raise KeyError(f"Unknown style '{name}'. Available: {', '.join(STYLES)}")
    return STYLES[name]


def list_styles() -> list[dict[str, str]]:
    return [
        {"name": s.name, "family": s.family, "description": s.description}
        for s in STYLES.values()
    ]
