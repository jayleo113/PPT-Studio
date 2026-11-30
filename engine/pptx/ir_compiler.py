"""Presentation IR -> deck_spec.json compiler (Single Source of Truth projection)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _apply_style_token(el: dict[str, Any], style_token: str | None, ds: dict[str, Any]) -> None:
    if not style_token:
        return
    ts = ds.get("typeScale", {})
    token_map = {
        "heading.cover": ("heading", ts.get("coverTitle", 36), True, "text_primary"),
        "heading.slide": ("heading", ts.get("slideTitle", 22), True, "text_primary"),
        "heading.sub": ("heading", ts.get("subheading", 14), True, "accent"),
        "body.default": ("body", ts.get("body", 12.5), False, "text_secondary"),
        "caption.default": ("body", ts.get("caption", 9.5), False, "text_muted"),
        "kpi.hero": ("mono", ts.get("kpi", 36), True, "accent"),
        "mono.label": ("mono", ts.get("panelLabel", 11), True, "accent"),
    }
    if style_token in token_map:
        role, size, bold, color = token_map[style_token]
        el.setdefault("fontRole", role)
        el.setdefault("fontSize", size)
        el.setdefault("bold", bold)
        el.setdefault("color", color)


def compile_ir_to_deck_spec(
    ir_path: str | Path,
    out_spec_path: str | Path,
    design_system_path: str | Path | None = None,
    dataset_registry_path: str | Path | None = None,
    asset_manifest_path: str | Path | None = None,
) -> Path:
    ir = json.loads(Path(ir_path).read_text(encoding="utf-8"))
    ds = json.loads(Path(design_system_path).read_text(encoding="utf-8")) if design_system_path and Path(design_system_path).exists() else {}

    datasets: dict[str, Any] = {}
    if dataset_registry_path and Path(dataset_registry_path).exists():
        dr = json.loads(Path(dataset_registry_path).read_text(encoding="utf-8"))
        for d in dr.get("datasets", []):
            datasets[d["dataset_id"]] = d

    assets: dict[str, Any] = {}
    if asset_manifest_path and Path(asset_manifest_path).exists():
        am = json.loads(Path(asset_manifest_path).read_text(encoding="utf-8"))
        for a in am.get("assets", []):
            assets[a["asset_id"]] = a

    out_slides: list[dict[str, Any]] = []
    for s in ir.get("slides", []):
        out_els: list[dict[str, Any]] = []
        for el in s.get("elements", []):
            box = el["box"]
            out_el: dict[str, Any] = {
                "id": el["id"],
                "type": el["type"] if el["type"] not in ("diagram", "photo", "native_shape_group") else (
                    "image" if el["type"] in ("diagram", "photo") else "shape"
                ),
                "x": box[0],
                "y": box[1],
                "w": box[2],
                "h": box[3],
                "editability": el.get("editability", "native"),
            }
            # Copy explicit rendering props
            for k, v in el.items():
                if k not in ("id", "type", "box", "role", "style_token", "dataset_id", "asset_id"):
                    out_el[k] = v

            _apply_style_token(out_el, el.get("style_token"), ds)

            # Resolve dataset_id Single Source of Truth
            ds_id = el.get("dataset_id")
            if ds_id and ds_id in datasets:
                d_obj = datasets[ds_id]
                if out_el["type"] == "chart":
                    out_el.setdefault("labels", d_obj.get("labels", []))
                    out_el.setdefault("series", d_obj.get("series", []))
                    if "title" in d_obj:
                        out_el.setdefault("title", d_obj["title"])
                elif out_el["type"] == "table":
                    out_el.setdefault("rows", d_obj.get("rows", []))

            # Resolve asset_id Single Source of Truth
            as_id = el.get("asset_id")
            if as_id and as_id in assets:
                a_obj = assets[as_id]
                if out_el["type"] == "image":
                    out_el["path"] = a_obj["output_path"]
                    out_el.setdefault("sizing", {"type": "contain", "w": box[2], "h": box[3]})

            out_els.append(out_el)

        out_slides.append({
            "slide_id": s["slide_id"],
            "background": s.get("background", "background"),
            "notes": s.get("notes", ""),
            "elements": out_els,
        })

    deck_spec = {
        "schema_version": "1.0",
        "project_id": ir.get("project_id", ""),
        "meta": {
            "title": ir.get("title", "PPT-Studio Presentation"),
            "author": ir.get("author", "PPT-Studio"),
        },
        "slides": out_slides,
    }
    out_spec_path = Path(out_spec_path)
    out_spec_path.parent.mkdir(parents=True, exist_ok=True)
    out_spec_path.write_text(json.dumps(deck_spec, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_spec_path
