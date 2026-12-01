"""16:9 modular grid system, typography metrics, and CJK/Latin overflow estimation."""

from __future__ import annotations

from dataclasses import dataclass
import math
import unicodedata


SLIDE_WIDTH_IN = 13.333
SLIDE_HEIGHT_IN = 7.5


@dataclass(frozen=True)
class GridSpec:
    """12-column x 6-row modular grid on a 16:9 slide."""

    slide_w: float = SLIDE_WIDTH_IN
    slide_h: float = SLIDE_HEIGHT_IN
    margin_left: float = 0.65
    margin_right: float = 0.65
    margin_top: float = 0.55
    margin_bottom: float = 0.50
    cols: int = 12
    rows: int = 6
    col_gutter: float = 0.22
    row_gutter: float = 0.18

    @property
    def content_w(self) -> float:
        return self.slide_w - self.margin_left - self.margin_right

    @property
    def content_h(self) -> float:
        return self.slide_h - self.margin_top - self.margin_bottom

    @property
    def col_w(self) -> float:
        return (self.content_w - (self.cols - 1) * self.col_gutter) / self.cols

    @property
    def row_h(self) -> float:
        return (self.content_h - (self.rows - 1) * self.row_gutter) / self.rows

    def box(
        self,
        col_start: int,
        col_span: int,
        row_start: int,
        row_span: int,
    ) -> dict[str, float]:
        """Return {x, y, w, h} in inches for 1-indexed grid coordinates."""
        if not (1 <= col_start <= self.cols and col_start + col_span - 1 <= self.cols):
            raise ValueError(f"Column range ({col_start}, span={col_span}) out of 1..{self.cols}")
        if not (1 <= row_start <= self.rows and row_start + row_span - 1 <= self.rows):
            raise ValueError(f"Row range ({row_start}, span={row_span}) out of 1..{self.rows}")

        x = self.margin_left + (col_start - 1) * (self.col_w + self.col_gutter)
        y = self.margin_top + (row_start - 1) * (self.row_h + self.row_gutter)
        w = col_span * self.col_w + (col_span - 1) * self.col_gutter
        h = row_span * self.row_h + (row_span - 1) * self.row_gutter
        return {"x": round(x, 4), "y": round(y, 4), "w": round(w, 4), "h": round(h, 4)}


def is_cjk(ch: str) -> bool:
    """Return True if character is East Asian wide/fullwidth."""
    return unicodedata.east_asian_width(ch) in ("W", "F")


def estimate_text_height_in(
    text: str,
    box_width_in: float,
    font_size_pt: float,
    line_spacing: float = 1.25,
    pad_x_in: float = 0.14,
    pad_y_in: float = 0.10,
) -> float:
    """Estimate rendered height (inches) for mixed CJK/Latin text in a box."""
    usable_w_pt = max((box_width_in - pad_x_in) * 72.0, font_size_pt)
    paragraphs = text.split("\n")
    total_lines = 0
    for para in paragraphs:
        if not para.strip():
            total_lines += 1
            continue
        line_w_pt = 0.0
        lines_in_para = 1
        for ch in para:
            ch_w = font_size_pt * (1.02 if is_cjk(ch) else 0.56)
            if line_w_pt + ch_w > usable_w_pt:
                lines_in_para += 1
                line_w_pt = ch_w
            else:
                line_w_pt += ch_w
        total_lines += lines_in_para
    height_pt = total_lines * font_size_pt * line_spacing
    return round(height_pt / 72.0 + pad_y_in, 4)


def check_text_overflow(
    text: str,
    box_width_in: float,
    box_height_in: float,
    font_size_pt: float,
    line_spacing: float = 1.25,
) -> tuple[bool, float]:
    """Return (is_overflow, estimated_height_in)."""
    est_h = estimate_text_height_in(text, box_width_in, font_size_pt, line_spacing)
    return est_h > box_height_in * 1.03, est_h
