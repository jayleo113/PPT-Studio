"""Generate high-DPI programmatic visual assets for the 3 example decks."""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np


ROOT = Path(__file__).resolve().parent.parent


def make_scientific_assets(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False

    # 1. FlashSparse Architecture Diagram (high-DPI vector-clean PNG)
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.2)
    ax.axis("off")

    boxes = [
        (0.3, 1.5, 1.8, 1.2, "#F8FAFC", "#0F4C81", "Input Tokens\nQ, K, V (128K)"),
        (2.6, 1.5, 2.0, 1.2, "#EEF2F6", "#0F4C81", "Block-wise\nImportance Router"),
        (5.1, 2.2, 2.1, 1.1, "#E0F2FE", "#0F4C81", "Active KV Tiles\n(Top-k 18%)"),
        (5.1, 0.7, 2.1, 1.1, "#F1F5F9", "#64748B", "Pruned Tiles\n(Skipped in SRAM)"),
        (7.7, 1.5, 2.0, 1.2, "#0F4C81", "#0F4C81", "Fused Sparse\nFlashAttention"),
    ]
    for x, y, w, h, fc, ec, label in boxes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08", facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(rect)
        tc = "#FFFFFF" if fc == "#0F4C81" else "#0F172A"
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9.5, fontweight="bold", color=tc)

    arrows = [
        ((2.15, 2.1), (2.55, 2.1)),
        ((4.65, 2.3), (5.05, 2.75)),
        ((4.65, 1.9), (5.05, 1.25)),
        ((7.25, 2.75), (7.65, 2.1)),
    ]
    for p0, p1 in arrows:
        ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="->", color="#0F4C81", lw=1.8))

    ax.text(0.3, 3.85, "a  FlashSparse-128K Dual-Path Tile Scheduling Pipeline", fontsize=11, fontweight="bold", color="#0F172A")
    plt.tight_layout()
    fig.savefig(out_dir / "fig_architecture.png", dpi=220)
    plt.close(fig)

    # 2. Roofline Analysis Plot
    fig, ax = plt.subplots(figsize=(6.2, 4.2), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    oi = np.logspace(-1, 2.5, 200)
    mem_bw = 3.35 * oi * 1000  # GB/s -> GFLOP/s
    peak = np.minimum(mem_bw, 989000)  # H100 FP16 Tensor Peak
    ax.loglog(oi, peak / 1000.0, color="#0F172A", linewidth=2.2, label="H100 SXM Roofline")
    ax.scatter([18, 95, 165], [58, 310, 520], s=[70, 85, 110], color=["#64748B", "#B45309", "#0F4C81"], zorder=5)
    ax.annotate("Dense Attn\n(18 FLOP/B)", (18, 58), xytext=(6, 180), arrowprops=dict(arrowstyle="->", color="#64748B"), fontsize=8.5, color="#334155")
    ax.annotate("Static Window\n(95 FLOP/B)", (95, 310), xytext=(30, 520), arrowprops=dict(arrowstyle="->", color="#B45309"), fontsize=8.5, color="#B45309")
    ax.annotate("FlashSparse\n(165 FLOP/B)", (165, 520), xytext=(110, 180), arrowprops=dict(arrowstyle="->", color="#0F4C81"), fontsize=8.5, fontweight="bold", color="#0F4C81")
    ax.set_xlabel("Arithmetic Intensity (FLOPs / Byte)", fontsize=9.5, color="#334155")
    ax.set_ylabel("Attainable Throughput (TFLOP/s)", fontsize=9.5, color="#334155")
    ax.set_title("b  H100 SXM Roofline Utilization (128K Context)", loc="left", fontsize=10.5, fontweight="bold", color="#0F172A")
    ax.grid(True, which="major", linestyle="--", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    fig.savefig(out_dir / "fig_roofline.png", dpi=220)
    plt.close(fig)


def make_keynote_assets(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    # 1. Minimalist Workstation Hero Render (dark obsidian aesthetic)
    fig, ax = plt.subplots(figsize=(8.0, 5.2), dpi=220)
    fig.patch.set_facecolor("#0A0A0C")
    ax.set_facecolor("#0A0A0C")
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # Subtle radial glow behind chassis
    for r, alpha in [(2.4, 0.05), (1.8, 0.08), (1.2, 0.10)]:
        circ = patches.Circle((4.0, 2.6), r, facecolor="#2997FF", alpha=alpha, edgecolor="none")
        ax.add_patch(circ)

    # Anodized aluminum unibody chassis
    chassis = patches.FancyBboxPatch((2.1, 1.0), 3.8, 3.2, boxstyle="round,pad=0.02,rounding_size=0.22", facecolor="#1C1C21", edgecolor="#484852", linewidth=2.2)
    ax.add_patch(chassis)
    inner = patches.FancyBboxPatch((2.28, 1.18), 3.44, 2.84, boxstyle="round,pad=0.02,rounding_size=0.16", facecolor="#121216", edgecolor="#2C2C34", linewidth=1.2)
    ax.add_patch(inner)

    # Precision acoustic intake slots
    for i in range(9):
        y = 1.65 + i * 0.22
        ax.plot([2.7, 5.3], [y, y], color="#2E2E36", linewidth=2.0)

    # Minimalist blue power indicator
    ax.add_patch(patches.Circle((4.0, 1.38), 0.055, facecolor="#2997FF", edgecolor="none"))
    ax.text(4.0, 0.55, "AURA STUDIO ONE  ·  MACHINED 6061-T6 ALUMINUM", ha="center", va="center", fontsize=9, color="#8E8E93", fontweight="bold")
    plt.tight_layout()
    fig.savefig(out_dir / "hero_workstation.png", dpi=220, facecolor="#0A0A0C")
    plt.close(fig)

    # 2. Vapor-Chamber Thermal Cutaway
    fig, ax = plt.subplots(figsize=(7.5, 4.6), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 7.5)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    layers = [
        (0.8, 3.2, 5.9, 0.65, "#1D1D1F", "#FFFFFF", "Dual-Chamber 3D Vapor Plate (Copper-Nickel)"),
        (0.8, 2.25, 5.9, 0.65, "#F5F5F7", "#1D1D1F", "Zero-Turbulence Laminar Airflow Channel (19 dBA)"),
        (0.8, 1.3, 5.9, 0.65, "#E8F2FF", "#0066CC", "Unified SoC + 192GB HBM3e Substrate"),
    ]
    for x, y, w, h, fc, tc, txt in layers:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=fc, edgecolor="#D2D2D7", linewidth=1.2)
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=10, fontweight="bold", color=tc)

    ax.text(0.8, 4.2, "THERMAL ARCHITECTURE  ·  420W SUSTAINED AT 19 dBA", fontsize=10, fontweight="bold", color="#6E6E73")
    plt.tight_layout()
    fig.savefig(out_dir / "thermal_architecture.png", dpi=220, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    make_scientific_assets(ROOT / "examples" / "01-scientific-research" / "assets")
    make_keynote_assets(ROOT / "examples" / "03-apple-keynote-launch" / "assets")
    print("Generated programmatic assets for Examples 01 and 03.")
