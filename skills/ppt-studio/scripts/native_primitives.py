"""Style-aware native python-pptx primitives (three-line tables, charts, source footers)."""

from __future__ import annotations

from typing import Any

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from styles import StyleTokens


def _rgb(hex_str: str) -> RGBColor:
    clean = hex_str.lstrip("#")
    return RGBColor(int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def _set_cell_border(cell: Any, side: str, hex_color: str | None, pt_width: float = 1.0) -> None:
    """Set or clear a single border side ('lnT', 'lnB', 'lnL', 'lnR') on a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    existing = tc_pr.find(qn(f"a:{side}"))
    if existing is not None:
        tc_pr.remove(existing)
    ln = etree.SubElement(tc_pr, qn(f"a:{side}"))
    if hex_color is None:
        etree.SubElement(ln, qn("a:noFill"))
    else:
        ln.set("w", str(int(pt_width * 12700)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solid = etree.SubElement(ln, qn("a:solidFill"))
        srgb = etree.SubElement(solid, qn("a:srgbClr"))
        srgb.set("val", hex_color.lstrip("#").upper())


def _is_numeric_cell(text: str) -> bool:
    s = text.strip().replace(",", "").replace("%", "").replace("$", "").replace("+", "").replace("-", "")
    if not s:
        return False
    return s.replace(".", "", 1).isdigit()


def add_academic_three_line_table(
    slide: Any,
    box_in: tuple[float, float, float, float],
    rows: list[list[Any]],
    style: StyleTokens,
    col_aligns: list[str] | None = None,
) -> Any:
    """Add an academic/editorial three-line table (thick top/bottom rules, thin header rule, zero vertical lines)."""
    if not rows:
        raise ValueError("rows must be non-empty")
    x, y, w, h = box_in
    n_rows = len(rows)
    n_cols = max(len(r) for r in rows)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table

    for r_idx, row_vals in enumerate(rows):
        for c_idx in range(n_cols):
            val = str(row_vals[c_idx]) if c_idx < len(row_vals) else ""
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.background()
            cell.text = val

            # Borders: top & bottom thick on outer edges, thin header rule below row 0, zero vertical lines
            _set_cell_border(cell, "lnL", None)
            _set_cell_border(cell, "lnR", None)
            _set_cell_border(cell, "lnT", style.ink if r_idx == 0 else None, 1.5)
            if r_idx == 0:
                _set_cell_border(cell, "lnB", style.ink, 0.85)
            elif r_idx == n_rows - 1:
                _set_cell_border(cell, "lnB", style.ink, 1.5)
            else:
                _set_cell_border(cell, "lnB", style.line_subtle, 0.4)

            # Alignment: explicit col_aligns or auto right-align numeric columns (non-header)
            align = PP_ALIGN.LEFT
            if col_aligns and c_idx < len(col_aligns):
                a_key = col_aligns[c_idx].lower()
                align = {"right": PP_ALIGN.RIGHT, "center": PP_ALIGN.CENTER}.get(a_key, PP_ALIGN.LEFT)
            elif r_idx > 0 and _is_numeric_cell(val):
                align = PP_ALIGN.RIGHT

            for p in cell.text_frame.paragraphs:
                p.alignment = align
                p.font.size = Pt(12 if r_idx == 0 else 11.5)
                p.font.bold = r_idx == 0
                p.font.color.rgb = _rgb(style.ink if r_idx == 0 else style.text_body)

    return tbl_shape


def add_styled_native_chart(
    slide: Any,
    box_in: tuple[float, float, float, float],
    dataset: dict[str, Any],
    chart_type: str,
    style: StyleTokens,
) -> Any:
    """Add a style-aware native PowerPoint chart (column, bar, line, or stacked waterfall)."""
    x, y, w, h = box_in
    ctype = (chart_type or "bar").lower()
    labels = dataset.get("labels", [])
    series = dataset.get("series", [])

    chart_data = CategoryChartData()
    chart_data.categories = labels

    if ctype == "waterfall" and series:
        vals = [float(v) for v in series[0].get("values", [])]
        bases: list[float] = []
        deltas: list[float] = []
        running = 0.0
        for i, v in enumerate(vals):
            if i == 0 or i == len(vals) - 1:
                bases.append(0.0)
                deltas.append(abs(v))
                running = v
            else:
                if v >= 0:
                    bases.append(running)
                    deltas.append(v)
                    running += v
                else:
                    running += v
                    bases.append(running)
                    deltas.append(abs(v))
        chart_data.add_series("Base", bases)
        chart_data.add_series(series[0].get("name", "Delta"), deltas)
        xl_type = XL_CHART_TYPE.COLUMN_STACKED
    else:
        for ser in series:
            chart_data.add_series(ser.get("name", "Series"), ser.get("values", []))
        if ctype == "line":
            xl_type = XL_CHART_TYPE.LINE_MARKERS
        elif ctype in {"hbar", "horizontal_bar"}:
            xl_type = XL_CHART_TYPE.BAR_CLUSTERED
        else:
            xl_type = XL_CHART_TYPE.COLUMN_CLUSTERED

    chart_frame = slide.shapes.add_chart(xl_type, Inches(x), Inches(y), Inches(w), Inches(h), chart_data)
    chart = chart_frame.chart
    palette = [style.accent, style.ink, style.text_secondary, style.accent_ink]

    if ctype == "waterfall" and len(chart.series) >= 2:
        chart.series[0].format.fill.background()
        chart.series[0].format.line.fill.background()
        chart.series[1].format.fill.solid()
        chart.series[1].format.fill.fore_color.rgb = _rgb(style.accent)
        chart.has_legend = False
    else:
        for si, ser in enumerate(chart.series):
            col = _rgb(palette[si % len(palette)])
            if ctype == "line":
                ser.format.line.color.rgb = col
            else:
                ser.format.fill.solid()
                ser.format.fill.fore_color.rgb = col
        chart.has_legend = len(series) > 1

    try:
        chart.value_axis.has_major_gridlines = False
    except Exception:
        pass
    try:
        chart.category_axis.has_major_gridlines = False
    except Exception:
        pass

    return chart_frame


def add_source_footer_bar(
    slide: Any,
    source_text: str,
    page_label: str,
    style: StyleTokens,
) -> list[Any]:
    """Add a restrained bottom hairline rule, source attribution, and page label."""
    rule = slide.shapes.add_shape(1, Inches(0.66), Inches(6.64), Inches(12.0), Inches(0.01))
    rule.fill.solid()
    rule.fill.fore_color.rgb = _rgb(style.line_subtle)
    rule.line.fill.background()

    src_tb = slide.shapes.add_textbox(Inches(0.66), Inches(6.74), Inches(10.2), Inches(0.35))
    p = src_tb.text_frame.paragraphs[0]
    p.text = source_text
    p.font.size = Pt(10.5)
    p.font.color.rgb = _rgb(style.text_helper)

    pg_tb = slide.shapes.add_textbox(Inches(11.1), Inches(6.74), Inches(1.56), Inches(0.35))
    pg_p = pg_tb.text_frame.paragraphs[0]
    pg_p.alignment = PP_ALIGN.RIGHT
    pg_p.text = page_label
    pg_p.font.size = Pt(10.5)
    pg_p.font.color.rgb = _rgb(style.text_helper)
    return [rule, src_tb, pg_tb]
