"""WCAG relative luminance & contrast verification for PPT-Studio design systems."""

from __future__ import annotations

from typing import Any


def _hex_to_rgb(hx: str) -> tuple[int, int, int]:
    s = hx.strip().lstrip("#")
    if len(s) != 6:
        return (17, 24, 39)
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _rel_luminance(hx: str) -> float:
    r, g, b = [c / 255.0 for c in _hex_to_rgb(hx)]
    def lin(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg_hex: str, bg_hex: str) -> float:
    l1 = _rel_luminance(fg_hex)
    l2 = _rel_luminance(bg_hex)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def audit_design_system_contrast(ds: dict[str, Any]) -> dict[str, Any]:
    pal = ds.get("palette", {})
    bg = pal.get("background", "#FFFFFF")
    checks = [
        ("text_primary on background", pal.get("text_primary", "#111111"), bg, 4.5),
        ("text_secondary on background", pal.get("text_secondary", "#333333"), bg, 4.5),
        ("accent on background (large/ui)", pal.get("accent", "#005EB8"), bg, 3.0),
    ]
    issues: list[dict[str, Any]] = []
    ratios: dict[str, float] = {}
    for label, fg, b, min_r in checks:
        r = contrast_ratio(fg, b)
        ratios[label] = r
        if r < min_r:
            issues.append({
                "pair": label,
                "fg": fg,
                "bg": b,
                "ratio": r,
                "required": min_r,
            })
    return {
        "status": "PASS" if not issues else "WARN",
        "ratios": ratios,
        "issues": issues,
    }
