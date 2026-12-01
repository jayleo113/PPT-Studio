"""Style-matched polymorphic TOC and section transition SVG generators for PPT-Studio."""

from __future__ import annotations

from dataclasses import dataclass
from xml.sax.saxutils import escape

from engine.design.styles import get_style
from engine.layout.grid import is_cjk


@dataclass(frozen=True)
class TocChapter:
    """One chapter entry on the table-of-contents slide."""

    number: str
    title: str
    summary: str


def _char_visual_width(ch: str) -> float:
    """Return visual width unit: 1.0 for CJK wide chars, 0.56 for ASCII/digits/Latin."""
    return 1.0 if is_cjk(ch) else 0.56


def _wrap_cjk_lines(text: str, max_units: float) -> list[str]:
    """Split text into balanced lines by visual width (1.0 CJK, 0.56 Latin/digit)."""
    text = text.strip()
    if not text:
        return [""]
    total_w = sum(_char_visual_width(c) for c in text)
    if total_w <= max_units:
        return [text]

    lines: list[str] = []
    buf: list[str] = []
    cur_w = 0.0
    last_break_idx = -1

    for ch in text:
        w = _char_visual_width(ch)
        if cur_w + w > max_units and buf:
            if last_break_idx >= max(1, len(buf) - 8):
                cut = last_break_idx + 1
                lines.append("".join(buf[:cut]).rstrip())
                rest = buf[cut:]
                buf = rest + [ch]
                cur_w = sum(_char_visual_width(c) for c in buf)
            else:
                lines.append("".join(buf).rstrip())
                buf = [ch]
                cur_w = w
            last_break_idx = -1
        else:
            buf.append(ch)
            cur_w += w
            if ch in "，。、；：！？—· ":
                last_break_idx = len(buf) - 1

    if buf:
        tail = "".join(buf).strip()
        if lines and len(tail) <= 2 and all(c in "，。、；：！？）】》”’" for c in tail):
            lines[-1] += tail
        elif tail:
            lines.append(tail)
    return lines or [text]


def render_toc_svg(
    style_name: str,
    headline: str,
    chapters: list[TocChapter],
    slide_num: int,
    total_slides: int,
    kicker: str = "00 · 汇报脉络",
    footer: str = "",
) -> str:
    """Generate a 1280x720 style-matched Table of Contents SVG with asymmetric or matrix layout."""
    t = get_style(style_name)
    n = max(1, len(chapters))
    body_svg: list[str] = []

    if n <= 3:
        # Asymmetric 4:8 split (Left 4 cols: kicker + headline; Right 8 cols: chapter items)
        head_lines = _wrap_cjk_lines(headline, max_units=11.5)
        head_svg = [
            f'  <text x="64" y="{246 + i * 48}" font-family="{t.display_font}" font-size="34" font-weight="bold" fill="{t.ink}">{escape(ln)}</text>'
            for i, ln in enumerate(head_lines)
        ]
        body_svg.extend(head_svg)
        body_svg.append(f'  <line x1="452" y1="186" x2="452" y2="604" stroke="{t.line}" stroke-width="1"/>')

        row_h = min(132, 410 // n)
        for idx, ch in enumerate(chapters):
            y = 196 + idx * row_h
            body_svg.append(
                f'  <text x="496" y="{y + 42}" font-family="{t.num_font}" font-size="34" font-weight="bold" fill="{t.accent_ink}">{escape(ch.number)}</text>\n'
                f'  <text x="572" y="{y + 38}" font-family="{t.display_font}" font-size="24" font-weight="bold" fill="{t.ink}">{escape(ch.title)}</text>\n'
                f'  <text x="572" y="{y + 72}" font-family="{t.body_font}" font-size="18" fill="{t.text_secondary}">{escape(ch.summary)}</text>'
            )
            if idx < n - 1:
                sep_y = y + row_h - 14
                body_svg.append(f'  <line x1="496" y1="{sep_y}" x2="1216" y2="{sep_y}" stroke="{t.line_subtle}" stroke-width="1"/>')

        header_svg = (
            f'  <rect x="64" y="42" width="36" height="3" fill="{t.accent}"/>\n'
            f'  <text x="64" y="78" font-family="{t.kicker_font}" font-size="16" font-weight="bold" letter-spacing="1.5" fill="{t.accent_ink}">{escape(kicker)}</text>\n'
            f'  <text x="1216" y="78" text-anchor="end" font-family="{t.kicker_font}" font-size="16" fill="{t.text_helper}">{slide_num:02d} / {total_slides:02d}</text>\n'
            f'  <line x1="64" y1="114" x2="1216" y2="114" stroke="{t.line}" stroke-width="1"/>'
        )
    elif t.family == "magazine":
        # Open 2-column typographic matrix for >=4 chapters in magazine style
        header_svg = (
            f'  <rect x="64" y="42" width="36" height="3" fill="{t.accent}"/>\n'
            f'  <text x="64" y="78" font-family="{t.kicker_font}" font-size="16" font-weight="bold" letter-spacing="1.5" fill="{t.accent_ink}">{escape(kicker)}</text>\n'
            f'  <text x="1216" y="78" text-anchor="end" font-family="{t.kicker_font}" font-size="16" fill="{t.text_helper}">{slide_num:02d} / {total_slides:02d}</text>\n'
            f'  <text x="64" y="132" font-family="{t.display_font}" font-size="38" font-weight="bold" fill="{t.ink}">{escape(headline)}</text>\n'
            f'  <line x1="64" y1="168" x2="1216" y2="168" stroke="{t.line}" stroke-width="1.5"/>'
        )
        col_x = [64, 668]
        row_y = [226, 434]
        body_svg.append(f'  <line x1="636" y1="204" x2="636" y2="604" stroke="{t.line_subtle}" stroke-width="1"/>')
        body_svg.append(f'  <line x1="64" y1="402" x2="1216" y2="402" stroke="{t.line_subtle}" stroke-width="1"/>')
        for idx, ch in enumerate(chapters):
            cx = col_x[idx % 2]
            ry = row_y[idx // 2] if idx // 2 < len(row_y) else row_y[-1] + 180
            title_lines = _wrap_cjk_lines(ch.title, max_units=19.5)
            sum_lines = _wrap_cjk_lines(ch.summary, max_units=25.0)
            body_svg.append(
                f'  <text x="{cx}" y="{ry + 32}" font-family="{t.num_font}" font-size="38" font-weight="bold" fill="{t.accent_ink}">{escape(ch.number)}</text>'
            )
            for ti, tl in enumerate(title_lines[:2]):
                body_svg.append(
                    f'  <text x="{cx + 72}" y="{ry + 26 + ti * 34}" font-family="{t.display_font}" font-size="23" font-weight="bold" fill="{t.ink}">{escape(tl)}</text>'
                )
            sum_y0 = ry + 34 + len(title_lines[:2]) * 34
            for si, sl in enumerate(sum_lines[:2]):
                body_svg.append(
                    f'  <text x="{cx + 72}" y="{sum_y0 + si * 28}" font-family="{t.body_font}" font-size="18" fill="{t.text_secondary}">{escape(sl)}</text>'
                )
    else:
        # Clean swiss list with hairline dividers
        header_svg = (
            f'  <rect x="64" y="42" width="36" height="3" fill="{t.accent}"/>\n'
            f'  <text x="64" y="78" font-family="{t.kicker_font}" font-size="16" font-weight="bold" letter-spacing="1.5" fill="{t.accent_ink}">{escape(kicker)}</text>\n'
            f'  <text x="1216" y="78" text-anchor="end" font-family="{t.kicker_font}" font-size="16" fill="{t.text_helper}">{slide_num:02d} / {total_slides:02d}</text>\n'
            f'  <text x="64" y="132" font-family="{t.display_font}" font-size="38" font-weight="bold" fill="{t.ink}">{escape(headline)}</text>\n'
            f'  <line x1="64" y1="168" x2="1216" y2="168" stroke="{t.line}" stroke-width="1.5"/>'
        )
        row_h = min(108, 415 // n)
        for idx, ch in enumerate(chapters):
            y = 216 + idx * row_h
            body_svg.append(
                f'  <text x="64" y="{y + 48}" font-family="{t.num_font}" font-size="38" font-weight="300" fill="{t.accent_ink}">{escape(ch.number)}</text>\n'
                f'  <text x="156" y="{y + 36}" font-family="{t.display_font}" font-size="25" font-weight="bold" fill="{t.ink}">{escape(ch.title)}</text>\n'
                f'  <text x="156" y="{y + 68}" font-family="{t.body_font}" font-size="18" fill="{t.text_secondary}">{escape(ch.summary)}</text>'
            )
            if idx < n - 1:
                sep_y = y + row_h - 14
                body_svg.append(f'  <line x1="64" y1="{sep_y}" x2="1216" y2="{sep_y}" stroke="{t.line_subtle}" stroke-width="1"/>')

    footer_svg = ""
    if footer:
        footer_svg = (
            f'  <line x1="64" y1="638" x2="1216" y2="638" stroke="{t.line_subtle}" stroke-width="1"/>\n'
            f'  <text x="64" y="674" font-family="{t.kicker_font}" font-size="14" fill="{t.text_helper}">{escape(footer)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
{header_svg}

{chr(10).join(body_svg)}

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
    """Generate a 1280x720 pure-typographic polymorphic transition SVG (no gray container cards)."""
    t = get_style(style_name)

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
                f'  <line x1="{px + 34}" y1="72" x2="{px + 66}" y2="72" stroke="{t.line}" stroke-width="1"/>'
            )
        px += 80

    active_num = all_chapter_numbers[chapter_index - 1]

    if t.family == "swiss":
        # Swiss Internationalism: 112px thin giant numeral + 1px hairline + right-side title
        title_lines = _wrap_cjk_lines(chapter_title, max_units=19.0)
        title_start_y = 296 if len(title_lines) == 1 else 274
        title_svg = [
            f'  <text x="348" y="{title_start_y + i * 58}" font-family="{t.display_font}" font-size="42" font-weight="300" fill="{t.ink}">{escape(ln)}</text>'
            for i, ln in enumerate(title_lines)
        ]
        bridge_y0 = title_start_y + len(title_lines) * 58 + 26
        bridge_lines = _wrap_cjk_lines(bridge_line, max_units=36.0)
        bridge_svg = [
            f'  <text x="348" y="{bridge_y0 + i * 34}" font-family="{t.body_font}" font-size="21" fill="{t.text_secondary}">{escape(ln)}</text>'
            for i, ln in enumerate(bridge_lines)
        ]
        main_svg = f"""  <text x="64" y="346" font-family="{t.num_font}" font-size="112" font-weight="300" fill="{t.accent}">{escape(active_num)}</text>
  <line x1="296" y1="210" x2="296" y2="540" stroke="{t.line}" stroke-width="1"/>
{chr(10).join(title_svg)}
{chr(10).join(bridge_svg)}"""
    else:
        # Magazine asymmetric split: generous whitespace + hairline rules + short accent bar
        title_lines = _wrap_cjk_lines(chapter_title, max_units=19.5)
        title_start_y = 286 if len(title_lines) == 1 else 264
        title_svg = [
            f'  <text x="380" y="{title_start_y + i * 60}" font-family="{t.display_font}" font-size="44" font-weight="bold" fill="{t.ink}">{escape(ln)}</text>'
            for i, ln in enumerate(title_lines)
        ]
        bridge_y0 = title_start_y + len(title_lines) * 60 + 30
        bridge_lines = _wrap_cjk_lines(bridge_line, max_units=34.0)
        bridge_svg = [
            f'  <text x="380" y="{bridge_y0 + i * 36}" font-family="{t.body_font}" font-size="22" fill="{t.text_secondary}">{escape(ln)}</text>'
            for i, ln in enumerate(bridge_lines)
        ]
        main_svg = f"""  <text x="64" y="318" font-family="{t.num_font}" font-size="92" font-weight="bold" fill="{t.accent}">{escape(active_num)}</text>
  <rect x="64" y="342" width="44" height="3" fill="{t.accent}"/>
  <line x1="332" y1="204" x2="332" y2="554" stroke="{t.line}" stroke-width="1"/>
{chr(10).join(title_svg)}
{chr(10).join(bridge_svg)}"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
{chr(10).join(progress_svg)}
  <text x="1216" y="78" text-anchor="end" font-family="{t.kicker_font}" font-size="16" fill="{t.text_helper}">{slide_num:02d} / {total_slides:02d}</text>
  <line x1="64" y1="114" x2="1216" y2="114" stroke="{t.line}" stroke-width="1"/>

{main_svg}
</svg>"""
