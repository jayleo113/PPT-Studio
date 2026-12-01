"""Style-matched TOC and section transition SVG generators for PPT-Studio."""

from __future__ import annotations

from dataclasses import dataclass
from xml.sax.saxutils import escape

from engine.design.styles import get_style


@dataclass(frozen=True)
class TocChapter:
    """One chapter entry on the table-of-contents slide."""

    number: str
    title: str
    summary: str


def _wrap_cjk_lines(text: str, max_chars: int) -> list[str]:
    """Split text into balanced lines for SVG <text> without clipping."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]
    lines: list[str] = []
    remaining = text
    while len(remaining) > max_chars:
        cut = max_chars
        for idx in range(max_chars, max(1, max_chars - 8), -1):
            if remaining[idx - 1] in "，。、；：！？—· ":
                cut = idx
                break
        lines.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        if lines and len(remaining) <= 2 and all(ch in "，。、；：！？）】》”’" for ch in remaining):
            lines[-1] += remaining
        else:
            lines.append(remaining)
    return lines


def render_toc_svg(
    style_name: str,
    headline: str,
    chapters: list[TocChapter],
    slide_num: int,
    total_slides: int,
    kicker: str = "00 · 汇报脉络",
    footer: str = "",
) -> str:
    """Generate a 1280x720 style-matched Table of Contents SVG on light paper."""
    t = get_style(style_name)
    n = max(1, len(chapters))
    top_y = 216
    avail_h = 415
    row_h = min(108, avail_h // n)

    rows_svg: list[str] = []
    for idx, ch in enumerate(chapters):
        y = top_y + idx * row_h
        num_y = y + 48
        title_y = y + 36
        sum_y = y + 68
        rows_svg.append(
            f'  <text x="64" y="{num_y}" font-family="{t.num_font}" font-size="38" font-weight="bold" fill="{t.accent_ink}">{escape(ch.number)}</text>\n'
            f'  <text x="156" y="{title_y}" font-family="{t.display_font}" font-size="25" font-weight="bold" fill="{t.ink}">{escape(ch.title)}</text>\n'
            f'  <text x="156" y="{sum_y}" font-family="{t.body_font}" font-size="18" fill="{t.text_secondary}">{escape(ch.summary)}</text>'
        )
        if idx < n - 1:
            sep_y = y + row_h - 14
            rows_svg.append(
                f'  <line x1="64" y1="{sep_y}" x2="1216" y2="{sep_y}" stroke="{t.line_subtle}" stroke-width="1"/>'
            )

    footer_svg = ""
    if footer:
        footer_svg = (
            f'  <line x1="64" y1="638" x2="1216" y2="638" stroke="{t.line_subtle}" stroke-width="1"/>\n'
            f'  <text x="64" y="674" font-family="{t.kicker_font}" font-size="14" fill="{t.text_helper}">{escape(footer)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
  <rect x="64" y="42" width="36" height="3" fill="{t.accent}"/>
  <text x="64" y="78" font-family="{t.kicker_font}" font-size="16" font-weight="bold" letter-spacing="1.5" fill="{t.accent_ink}">{escape(kicker)}</text>
  <text x="1216" y="78" text-anchor="end" font-family="{t.kicker_font}" font-size="16" fill="{t.text_helper}">{slide_num:02d} / {total_slides:02d}</text>
  <text x="64" y="132" font-family="{t.display_font}" font-size="38" font-weight="bold" fill="{t.ink}">{escape(headline)}</text>
  <line x1="64" y1="168" x2="1216" y2="168" stroke="{t.line}" stroke-width="1.5"/>

{chr(10).join(rows_svg)}

{footer_svg}
</svg>"""


def render_transition_svg(
    style_name: str,
    chapter_index: int,
    chapter_title: str,
    bridge_line: str,
    all_chapter_numbers: list[str],
    slide_num: int,
    total_slides: int,
) -> str:
    """Generate a 1280x720 light-paper section transition SVG matching body slides smoothly."""
    t = get_style(style_name)

    # Top progress strip: 01 — 02 — 03 — 04 (active chapter highlighted in accent_ink)
    progress_svg: list[str] = []
    px = 64
    for idx, ch_num in enumerate(all_chapter_numbers, start=1):
        is_active = idx == chapter_index
        col = t.accent_ink if is_active else t.text_helper
        weight = "bold" if is_active else "normal"
        progress_svg.append(
            f'  <text x="{px}" y="78" font-family="{t.num_font}" font-size="17" font-weight="{weight}" fill="{col}">{escape(ch_num)}</text>'
        )
        if is_active:
            progress_svg.append(f'  <rect x="{px}" y="88" width="24" height="3" fill="{t.accent}"/>')
        if idx < len(all_chapter_numbers):
            progress_svg.append(
                f'  <line x1="{px + 34}" y1="72" x2="{px + 66}" y2="72" stroke="{t.line}" stroke-width="1.5"/>'
            )
        px += 80

    active_num = all_chapter_numbers[chapter_index - 1]
    title_lines = _wrap_cjk_lines(chapter_title, max_chars=21)
    title_svg: list[str] = []
    title_start_y = 326 if len(title_lines) == 1 else 306
    for i, line in enumerate(title_lines):
        ty = title_start_y + i * 60
        title_svg.append(
            f'  <text x="116" y="{ty}" font-family="{t.display_font}" font-size="44" font-weight="bold" fill="{t.ink}">{escape(line)}</text>'
        )

    bridge_start_y = title_start_y + len(title_lines) * 60 + 28
    bridge_lines = _wrap_cjk_lines(bridge_line, max_chars=42)
    bridge_svg: list[str] = []
    for i, line in enumerate(bridge_lines):
        by = bridge_start_y + i * 36
        bridge_svg.append(
            f'  <text x="116" y="{by}" font-family="{t.body_font}" font-size="22" fill="{t.text_secondary}">{escape(line)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
{chr(10).join(progress_svg)}
  <text x="1216" y="78" text-anchor="end" font-family="{t.kicker_font}" font-size="16" fill="{t.text_helper}">{slide_num:02d} / {total_slides:02d}</text>
  <line x1="64" y1="114" x2="1216" y2="114" stroke="{t.line}" stroke-width="1.5"/>

  <rect x="64" y="182" width="1152" height="430" fill="{t.paper_alt}"/>
  <rect x="64" y="182" width="6" height="430" fill="{t.accent}"/>

  <text x="116" y="256" font-family="{t.num_font}" font-size="64" font-weight="bold" fill="{t.accent}">{escape(active_num)}</text>
  <rect x="206" y="234" width="44" height="3" fill="{t.accent}"/>

{chr(10).join(title_svg)}
{chr(10).join(bridge_svg)}
</svg>"""
