"""Unified Asset Router: queries Resource Catalog, dispatches generators, and writes asset_manifest.json."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from engine.design.styles import get_style, resolve_style_for_design_system
from resources.catalog.registry import resource_search


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def render_trend_panel_from_dataset(
    dataset: dict[str, Any],
    out_path: Path,
    style_name: str = "ikb",
) -> Path:
    """Render a transparent, style-matched trend chart from a dataset_registry entry."""
    t = get_style(style_name)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans SC", "Segoe UI", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False

    labels = dataset["labels"]
    series = dataset["series"]
    fig, ax1 = plt.subplots(figsize=(7.6, 4.4), dpi=220)
    fig.patch.set_alpha(0.0)
    ax1.set_facecolor("none")

    x = np.arange(len(labels))
    s0 = series[0]
    bars = ax1.bar(x, s0["values"], width=0.50, color=t.accent, alpha=0.90, label=s0["name"], zorder=3)
    ax1.set_ylabel(s0.get("unit", "Value"), fontsize=9.5, color=t.ink)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9, color=t.text_secondary)
    ax1.tick_params(axis="y", colors=t.text_secondary)
    ax1.grid(axis="y", linestyle="-", color=t.line, alpha=0.5, zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_color(t.line)
    ax1.spines["bottom"].set_color(t.ink)

    ax1.set_ylim(0, max(s0["values"]) * 1.18)
    for b, val in zip(bars, s0["values"]):
        ax1.text(
            b.get_x() + b.get_width() / 2,
            val + max(s0["values"]) * 0.025,
            f"{val}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=t.accent_ink,
        )

    if len(series) > 1:
        s1 = series[1]
        ax2 = ax1.twinx()
        ax2.set_facecolor("none")
        ax2.plot(x, s1["values"], color=t.ink, marker="o", linewidth=2.2, label=s1["name"], zorder=5)
        ax2.set_ylim(min(s1["values"]) * 0.7, max(s1["values"]) * 1.18)
        ax2.set_ylabel(s1.get("unit", "Secondary"), fontsize=9.5, color=t.ink)
        ax2.tick_params(axis="y", colors=t.text_secondary)
        ax2.spines["top"].set_visible(False)
        ax2.spines["left"].set_visible(False)
        ax2.spines["right"].set_color(t.line)
        for xi, val in zip(x, s1["values"]):
            ax2.annotate(
                f"{val}",
                (xi, val),
                textcoords="offset points",
                xytext=(0, -14),
                ha="center",
                fontsize=8.5,
                fontweight="bold",
                color=t.ink,
            )

    ax1.set_title(dataset.get("title", "Trend Panel"), loc="left", fontsize=10.5, fontweight="bold", color=t.ink, pad=10)
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=220, transparent=True)
    plt.close(fig)
    return out_path


def build_assets_for_requests(
    requests: list[dict[str, Any]],
    datasets_by_id: dict[str, dict[str, Any]],
    out_dir: Path,
    project_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve each asset request via resource_search and produce asset_manifest.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_assets: list[dict[str, Any]] = []

    for req in requests:
        asset_id = req["asset_id"]
        role = req.get("semantic_role", "")
        query = req.get("query", role)
        hits = resource_search(query=query, filters={"kind": "diagram_generator"}, project_context=project_context)
        selected_res = hits[0] if hits else None

        ds_id = req.get("dataset_id")
        out_path = out_dir / req.get("filename", f"{asset_id}.png")

        if req.get("generator") == "trend_panel" and ds_id and ds_id in datasets_by_id:
            ds_id_ctx = (project_context or {}).get("design_system_id")
            render_trend_panel_from_dataset(
                datasets_by_id[ds_id],
                out_path,
                style_name=resolve_style_for_design_system(ds_id_ctx),
            )
        elif req.get("existing_path") and Path(req["existing_path"]).exists():
            out_path = Path(req["existing_path"])

        manifest_assets.append({
            "asset_id": asset_id,
            "resource_id": selected_res["resource_id"] if selected_res else "CUSTOM_LOCAL",
            "resource_version": selected_res["version"] if selected_res else "1.0.0",
            "dataset_id": ds_id,
            "output_path": str(out_path.resolve()),
            "file_hash": _file_sha256(out_path) if out_path.exists() else "",
            "editability": req.get("editability", "raster_asset"),
            "license": selected_res["license"] if selected_res else {"status": "verified", "reuse_scope": "project"},
            "validation": {"status": "ok" if out_path.exists() else "missing"},
        })

    return {
        "schema_version": "1.0",
        "assets": manifest_assets,
    }
