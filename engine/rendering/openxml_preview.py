"""High-fidelity OpenXML-to-PNG preview renderer for sandboxed/headless inspection.

Reads actual .pptx geometry, shapes, tables, embedded images, native charts, and
text frames via python-pptx, and renders 1920x1080 PNGs + a contact sheet using
installed Windows fonts, Pillow, and matplotlib.
"""

from __future__ import annotations

import io
from pathlib import Path
import re
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN


FONT_DIRS = [Path("C:/Windows/Fonts")]
FONT_MAP = {
    "microsoft yahei ui": ("msyh.ttc", "msyhbd.ttc"),
    "microsoft yahei": ("msyh.ttc", "msyhbd.ttc"),
    "microsoft yahei light": ("msyhl.ttc", "msyh.ttc"),
    "noto sans sc": ("NotoSansSC-VF.ttf", "NotoSansSC-VF.ttf"),
    "noto sans sc thin": ("msyhl.ttc", "NotoSansSC-VF.ttf"),
    "noto sans sc light": ("msyhl.ttc", "NotoSansSC-VF.ttf"),
    "noto sans sc medium": ("NotoSansSC-VF.ttf", "NotoSansSC-VF.ttf"),
    "noto sans sc black": ("NotoSansSC-VF.ttf", "NotoSansSC-VF.ttf"),
    "segoe ui": ("segoeui.ttf", "segoeuib.ttf"),
    "segoe ui light": ("segoeuil.ttf", "segoeui.ttf"),
    "segoe ui semibold": ("seguisb.ttf", "segoeuib.ttf"),
    "arial": ("arial.ttf", "arialbd.ttf"),
    "georgia": ("georgia.ttf", "georgiab.ttf"),
    "garamond": ("GARA.TTF", "GARABD.TTF"),
    "times new roman": ("times.ttf", "timesbd.ttf"),
    "consolas": ("consola.ttf", "consolab.ttf"),
    "calibri": ("calibri.ttf", "calibrib.ttf"),
}


def _find_font(font_name: str | None, bold: bool = False, size_px: int = 24) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    key = (font_name or "microsoft yahei ui").strip().lower()
    candidates: list[str] = []
    if key in FONT_MAP:
        reg, bld = FONT_MAP[key]
        candidates.append(bld if bold else reg)
        candidates.append(reg)
    candidates.extend(["msyhbd.ttc" if bold else "msyh.ttc", "arialbd.ttf" if bold else "arial.ttf"])

    for d in FONT_DIRS:
        for fname in candidates:
            p = d / fname
            if p.exists():
                try:
                    return ImageFont.truetype(str(p), size=max(size_px, 8))
                except Exception:
                    continue
    return ImageFont.load_default()


def _rgb_tuple(rgb: RGBColor | None, default: tuple[int, int, int] = (17, 24, 39)) -> tuple[int, int, int]:
    if rgb is None:
        return default
    return (rgb[0], rgb[1], rgb[2])


def _extract_fill_rgb(fill_obj: Any) -> tuple[int, int, int] | None:
    try:
        if fill_obj.type is not None and hasattr(fill_obj, "fore_color") and fill_obj.fore_color.rgb is not None:
            return _rgb_tuple(fill_obj.fore_color.rgb)
    except Exception:
        pass
    return None


def _extract_line_rgb(line_obj: Any) -> tuple[int, int, int] | None:
    try:
        if line_obj.fill.type is not None and line_obj.color.rgb is not None:
            return _rgb_tuple(line_obj.color.rgb)
    except Exception:
        pass
    return None


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    lines: list[str] = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        cur = ""
        for ch in para:
            test = cur + ch
            bbox = draw.textbbox((0, 0), test, font=font)
            if bbox[2] - bbox[0] <= max_w or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = ch
        if cur:
            lines.append(cur)
    return lines


def _render_chart_image(shape: Any, w_px: int, h_px: int) -> Image.Image:
    chart = shape.chart
    dpi = 150
    fig, ax = plt.subplots(figsize=(max(w_px / dpi, 1.5), max(h_px / dpi, 1.0)), dpi=dpi)
    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    default_colors = ["#1D4ED8", "#0F766E", "#64748B", "#DC2626", "#D97706"]
    series_list = list(chart.series)
    cats: list[str] = []
    try:
        cats = [str(c) for c in chart.plots[0].categories]
    except Exception:
        pass

    ctype = chart.chart_type
    if ctype in (XL_CHART_TYPE.PIE, XL_CHART_TYPE.DOUGHNUT):
        vals = list(series_list[0].values) if series_list else [1]
        labels = cats if len(cats) == len(vals) else [f"S{i+1}" for i in range(len(vals))]
        wedgeprops = {"width": 0.45} if ctype == XL_CHART_TYPE.DOUGHNUT else None
        ax.pie(vals, labels=labels, autopct="%1.0f%%", colors=default_colors[: len(vals)], wedgeprops=wedgeprops, textprops={"fontsize": 8})
    elif ctype in (XL_CHART_TYPE.LINE, XL_CHART_TYPE.LINE_MARKERS):
        x = np.arange(len(cats)) if cats else np.arange(len(series_list[0].values) if series_list else 0)
        for idx, s in enumerate(series_list):
            color = default_colors[idx % len(default_colors)]
            ax.plot(x, list(s.values), marker="o", linewidth=2, label=s.name, color=color)
        if cats:
            ax.set_xticks(x)
            ax.set_xticklabels(cats, fontsize=8)
        ax.grid(axis="y", linestyle="-", alpha=0.25)
    elif ctype == XL_CHART_TYPE.XY_SCATTER:
        for idx, s in enumerate(series_list):
            color = default_colors[idx % len(default_colors)]
            xs = list(s.x_values) if hasattr(s, "x_values") else list(range(len(s.values)))
            ax.scatter(xs, list(s.values), label=s.name, color=color, s=28)
        ax.grid(True, linestyle="-", alpha=0.25)
    else:
        n_series = max(len(series_list), 1)
        n_cats = len(cats) if cats else (len(series_list[0].values) if series_list else 0)
        x = np.arange(n_cats)
        width = 0.72 / n_series
        for idx, s in enumerate(series_list):
            color = default_colors[idx % len(default_colors)]
            offset = (idx - (n_series - 1) / 2.0) * width
            ax.bar(x + offset, list(s.values), width=width, label=s.name, color=color)
        if cats:
            ax.set_xticks(x)
            ax.set_xticklabels(cats, fontsize=8)
        ax.grid(axis="y", linestyle="-", alpha=0.25)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=8)
    if len(series_list) > 1 and ctype not in (XL_CHART_TYPE.PIE, XL_CHART_TYPE.DOUGHNUT):
        ax.legend(fontsize=7.5, frameon=False, loc="best")
    if chart.has_title and chart.chart_title.has_text_frame:
        ax.set_title(chart.chart_title.text_frame.text.strip(), fontsize=10, fontweight="bold", pad=8)

    plt.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGBA").resize((max(w_px, 1), max(h_px, 1)), Image.Resampling.LANCZOS)


def render_pptx_preview(
    pptx_path: str | Path,
    out_dir: str | Path,
    width: int = 1920,
    height: int = 1080,
) -> dict[str, Any]:
    """Render every slide of pptx_path to PNG and build contact_sheet.png."""
    pptx_path = Path(pptx_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    prs = Presentation(str(pptx_path))
    sx = width / float(prs.slide_width)
    sy = height / float(prs.slide_height)

    slide_paths: list[Path] = []
    for idx, slide in enumerate(prs.slides, start=1):
        bg_rgb = _extract_fill_rgb(slide.background.fill) or (255, 255, 255)
        img = Image.new("RGBA", (width, height), bg_rgb + (255,))
        draw = ImageDraw.Draw(img)

        for shape in slide.shapes:
            x = int(round(shape.left * sx))
            y = int(round(shape.top * sy))
            w = max(int(round(shape.width * sx)), 1)
            h = max(int(round(shape.height * sy)), 1)

            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    pic = Image.open(io.BytesIO(shape.image.blob)).convert("RGBA")
                    pic = pic.resize((w, h), Image.Resampling.LANCZOS)
                    img.alpha_composite(pic, (x, y))
                except Exception:
                    draw.rectangle([x, y, x + w, y + h], outline=(200, 50, 50), width=2)
                continue

            if shape.has_chart:
                try:
                    chart_img = _render_chart_image(shape, w, h)
                    img.alpha_composite(chart_img, (x, y))
                except Exception:
                    draw.rectangle([x, y, x + w, y + h], outline=(100, 116, 139), width=2)
                continue

            if shape.has_table:
                tbl = shape.table
                row_ys = [y]
                for r in tbl.rows:
                    row_ys.append(row_ys[-1] + max(int(round(r.height * sy)), 24))
                col_xs = [x]
                for c in tbl.columns:
                    col_xs.append(col_xs[-1] + max(int(round(c.width * sx)), 30))
                for r_idx, row in enumerate(tbl.rows):
                    for c_idx, cell in enumerate(row.cells):
                        cx0, cy0 = col_xs[c_idx], row_ys[r_idx]
                        cx1, cy1 = col_xs[c_idx + 1], row_ys[r_idx + 1]
                        cfill = _extract_fill_rgb(cell.fill)
                        if cfill:
                            draw.rectangle([cx0, cy0, cx1, cy1], fill=cfill + (255,))
                        draw.rectangle([cx0, cy0, cx1, cy1], outline=(203, 213, 225, 255), width=1)
                        txt = cell.text.strip()
                        if txt:
                            font_sz = 15 if r_idx == 0 else 14
                            font = _find_font("Microsoft YaHei UI", bold=(r_idx == 0), size_px=font_sz)
                            draw.text((cx0 + 8, cy0 + 6), txt[:80], fill=(17, 24, 39, 255), font=font)
                continue

            # Shapes / Lines
            fill_rgb = _extract_fill_rgb(shape.fill) if hasattr(shape, "fill") else None
            line_rgb = _extract_line_rgb(shape.line) if hasattr(shape, "line") else None
            if shape.shape_type == MSO_SHAPE_TYPE.LINE or (h <= 3 and line_rgb):
                draw.line([(x, y), (x + w, y + h)], fill=(line_rgb or (148, 163, 184)) + (255,), width=max(int(round(1.5)), 2))
            elif fill_rgb or line_rgb:
                fill_rgba = (fill_rgb + (255,)) if fill_rgb else None
                outline_rgba = (line_rgb + (255,)) if line_rgb else None
                draw.rectangle([x, y, x + w, y + h], fill=fill_rgba, outline=outline_rgba, width=2 if outline_rgba else 0)

            # Text frame
            if shape.has_text_frame:
                tf = shape.text_frame
                cur_y = y + 4
                for para in tf.paragraphs:
                    text = para.text
                    if not text.strip():
                        cur_y += 14
                        continue
                    first_run = para.runs[0] if para.runs else None
                    pt = (first_run.font.size.pt if first_run and first_run.font.size else 14)
                    px_size = max(int(round(pt * (height / 540.0))), 10)
                    bold = bool(first_run.font.bold) if first_run else False
                    fname = first_run.font.name if first_run and first_run.font.name else "Microsoft YaHei UI"
                    color = (17, 24, 39)
                    try:
                        if first_run and first_run.font.color and first_run.font.color.rgb:
                            color = _rgb_tuple(first_run.font.color.rgb)
                    except Exception:
                        pass
                    font = _find_font(fname, bold=bold, size_px=px_size)
                    wrapped = _wrap_text(draw, text, font, max(w - 12, 20))
                    line_h = int(round(px_size * 1.28))
                    for line in wrapped:
                        if cur_y > y + h + 20:
                            break
                        bbox = draw.textbbox((0, 0), line, font=font)
                        lw = bbox[2] - bbox[0]
                        tx = x + 6
                        if para.alignment == PP_ALIGN.CENTER:
                            tx = x + max((w - lw) // 2, 0)
                        elif para.alignment == PP_ALIGN.RIGHT:
                            tx = x + max(w - lw - 6, 0)
                        draw.text((tx, cur_y), line, fill=color + (255,), font=font)
                        cur_y += line_h
                    cur_y += 4

        out_png = out_dir / f"slide-{idx:02d}.png"
        img.convert("RGB").save(out_png, "PNG")
        slide_paths.append(out_png)

    contact_path = build_contact_sheet(slide_paths, out_dir / "contact_sheet.png")
    return {
        "status": "ok",
        "renderer": "openxml-preview",
        "pptx": str(pptx_path),
        "out_dir": str(out_dir),
        "slide_count": len(slide_paths),
        "width": width,
        "height": height,
        "slides": [str(p) for p in slide_paths],
        "contact_sheet": str(contact_path),
    }


def build_contact_sheet(slide_paths: list[Path], out_path: Path, cols: int = 4) -> Path:
    """Assemble slide PNGs into a numbered grid overview image."""
    if not slide_paths:
        raise ValueError("No slide images provided for contact sheet")
    thumb_w, thumb_h = 480, 270
    pad = 24
    rows = (len(slide_paths) + cols - 1) // cols
    sheet_w = cols * thumb_w + (cols + 1) * pad
    sheet_h = rows * thumb_h + (rows + 1) * pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (241, 245, 249))
    draw = ImageDraw.Draw(sheet)
    label_font = _find_font("Segoe UI", bold=True, size_px=16)

    for i, sp in enumerate(slide_paths):
        r, c = divmod(i, cols)
        x = pad + c * (thumb_w + pad)
        y = pad + r * (thumb_h + pad)
        im = Image.open(sp).convert("RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y, x + thumb_w, y + thumb_h], outline=(148, 163, 184), width=2)
        draw.rectangle([x + 6, y + 6, x + 44, y + 30], fill=(15, 23, 42))
        draw.text((x + 14, y + 9), f"{i+1:02d}", fill=(255, 255, 255), font=label_font)

    sheet.save(out_path, "PNG")
    return out_path
