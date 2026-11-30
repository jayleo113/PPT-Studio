"""PPT-Studio Visual Asset Engine: Publication-grade Scientific & Business Visuals."""

from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np


def _setup_fonts() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Segoe UI", "Arial"]
    plt.rcParams["axes.unicode_minus"] = False


# ============================================================================
# 1. SCIENTIFIC VISUALS (FlashSparse-128K)
# ============================================================================

def generate_scientific_visuals(out_dir: Path) -> dict[str, Path]:
    _setup_fonts()
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}

    # A. 2-Panel Attention Sparsity Matrix + Tensor Routing Mechanism
    fig = plt.figure(figsize=(11.5, 4.8), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 1.15], wspace=0.22)

    # Panel a: 32x32 Block Causal Attention Sparsity Heatmap
    ax1 = fig.add_subplot(gs[0, 0])
    n = 32
    mat = np.zeros((n, n))
    rng = np.random.default_rng(42)
    for i in range(n):
        for j in range(i + 1):
            if j <= 1:  # Attention sink blocks
                mat[i, j] = 2.0
            elif i - j <= 2:  # Local sliding window
                mat[i, j] = 2.0
            elif rng.random() < 0.14:  # Dynamically routed Top-k active KV tiles
                mat[i, j] = 1.4
            else:  # Pruned tiles (skipped in SRAM)
                mat[i, j] = 0.35

    cmap_colors = {0.0: "#FFFFFF", 0.35: "#E2E8F0", 1.4: "#38BDF8", 2.0: "#0F4C81"}
    rgb_img = np.ones((n, n, 3))
    for i in range(n):
        for j in range(n):
            hx = cmap_colors[mat[i, j]]
            rgb_img[i, j] = [int(hx[1:3], 16) / 255.0, int(hx[3:5], 16) / 255.0, int(hx[5:7], 16) / 255.0]

    ax1.imshow(rgb_img, interpolation="nearest")
    ax1.set_title("a  Schematic 32x32 Block-Sparsity (Downsampled from 128K)", loc="left", fontsize=9.8, fontweight="bold", color="#0F172A", pad=10)
    ax1.set_xlabel("Key-Value Block Index (1 block = 64x64 tokens scaled)", fontsize=8.5, color="#334155")
    ax1.set_ylabel("Query Block Index", fontsize=8.5, color="#334155")
    ax1.set_xticks([0, 8, 16, 24, 31])
    ax1.set_yticks([0, 8, 16, 24, 31])
    ax1.tick_params(labelsize=8, colors="#475569")

    legend_handles = [
        patches.Patch(color="#0F4C81", label="Sink + Local Window (Always Active)"),
        patches.Patch(color="#38BDF8", label="Dynamic Top-k Routed KV Tiles"),
        patches.Patch(color="#E2E8F0", label="Pruned Tiles (Skipped in HBM)"),
    ]
    ax1.legend(handles=legend_handles, loc="upper right", fontsize=7.5, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")

    # Panel b: Tensor Shape & Router Pipeline
    ax2 = fig.add_subplot(gs[0, 1])
    ax2.set_xlim(0, 11.2)
    ax2.set_ylim(0, 6.2)
    ax2.axis("off")
    ax2.set_title("b  Dynamic Block-Router & SRAM Gather Flow", loc="left", fontsize=10.5, fontweight="bold", color="#0F172A", pad=10)

    nodes = [
        (0.15, 4.2, 3.3, 1.2, "#F8FAFC", "#0F4C81", "Query Tile Q_i\n[B, H, 64, d]"),
        (0.15, 2.2, 3.3, 1.2, "#F8FAFC", "#64748B", "Key Envelope K_env\n[B, H, N_blk, d]\n(2.1% Mem)"),
        (4.1, 3.15, 3.0, 1.35, "#E0F2FE", "#0F4C81", "Score & Top-k\nBitmask M_i\n(SRAM, <4% time)"),
        (7.75, 3.15, 3.25, 1.35, "#0F4C81", "#0F4C81", "Fused Sparse\nFlashAttention\nAttn(Q_i, K_M, V_M)"),
        (4.1, 0.7, 6.9, 1.15, "#F1F5F9", "#94A3B8", "Pruned KV Tiles (82% of Context): Zero HBM Read"),
    ]
    for x, y, w, h, fc, ec, txt in nodes:
        rect = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.1", facecolor=fc, edgecolor=ec, linewidth=1.4)
        ax2.add_patch(rect)
        tc = "#FFFFFF" if fc == "#0F4C81" else "#0F172A"
        ax2.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=7.6, fontweight="bold", color=tc)

    for p0, p1 in [((3.5, 4.8), (4.05, 4.05)), ((3.5, 2.8), (4.05, 3.65)), ((7.15, 3.82), (7.7, 3.82))]:
        ax2.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="->", color="#0F4C81", lw=1.6))
    ax2.annotate("", xy=(5.6, 1.9), xytext=(5.6, 3.1), arrowprops=dict(arrowstyle="->", color="#94A3B8", lw=1.4, ls="--"))

    plt.tight_layout()
    p_attn = out_dir / "fig_attention_mechanism_v2.png"
    fig.savefig(p_attn, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    outputs["attention"] = p_attn

    # B. GPU Memory Hierarchy & Roofline (Simulated Benchmark explicitly labeled)
    fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    oi = np.logspace(-1, 2.5, 200)
    peak = np.minimum(3.35 * oi * 1000, 989000) / 1000.0
    ax.loglog(oi, peak, color="#0F172A", linewidth=2.2, label="H100 SXM Roofline (989 TFLOP/s, 3.35 TB/s)")
    ax.axvline(295.2, color="#CBD5E1", linestyle=":", linewidth=1.2)
    ax.text(315, 18, "Ridge Point\n295 FLOP/B", fontsize=8, color="#64748B")

    pts = [(18, 58, "#64748B", "Dense Attn (18)"), (95, 310, "#B45309", "Static Window (95)"), (165, 520, "#0F4C81", "FlashSparse (165)")]
    for x, y, c, lbl in pts:
        ax.scatter([x], [y], s=95, color=c, zorder=5)
        ax.annotate(lbl, (x, y), xytext=(x * 0.45, y * 1.65), arrowprops=dict(arrowstyle="->", color=c, lw=1.2), fontsize=8.5, fontweight="bold", color=c)

    ax.set_xlabel("Arithmetic Intensity (FLOPs / Byte)", fontsize=9.5, color="#334155")
    ax.set_ylabel("Attainable Throughput (TFLOP/s)", fontsize=9.5, color="#334155")
    ax.set_title("H100 SXM Theoretical Roofline vs. Simulated Operating Points", loc="left", fontsize=10, fontweight="bold", color="#0F172A")
    ax.grid(True, which="major", linestyle="--", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    p_roof = out_dir / "fig_roofline_v2.png"
    fig.savefig(p_roof, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    outputs["roofline"] = p_roof

    return outputs


# ============================================================================
# 2. BUSINESS STRATEGY VISUALS (Industrial Global Strategy)
# ============================================================================

def generate_business_visuals(out_dir: Path) -> dict[str, Path]:
    _setup_fonts()
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}

    # A. Dual-Track Expansion Corridor Network (Schematic, not geographic map)
    fig, ax = plt.subplots(figsize=(7.6, 4.6), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)

    # Clean regional corridor zones instead of arbitrary landmass polygons
    zones = [
        (5, 32, 26, 20, "#EEF2F6", "#0E7490", "EUROPE CORRIDOR\n(M13+ SI & GDPR)"),
        (64, 34, 28, 18, "#E2E8F0", "#334E68", "CHINA BASE\n(R&D & HQ)"),
        (54, 4, 40, 22, "#DBEAFE", "#005EB8", "ASEAN CORRIDOR (M1–M12)\n18.6% CAGR | SAM $860M (2030E)"),
    ]
    for zx, zy, zw, zh, fc, ec, zlbl in zones:
        rect = patches.FancyBboxPatch((zx, zy), zw, zh, boxstyle="round,pad=0.3,rounding_size=2.0", facecolor=fc, edgecolor=ec, lw=1.1)
        ax.add_patch(rect)
        ax.text(zx + zw / 2, zy + zh - 3.5, zlbl, ha="center", va="top", fontsize=7.8, fontweight="bold", color=ec)

    hubs = [
        (78, 39, "#334E68", 100, "China HQ"),
        (74, 10, "#005EB8", 170, "Singapore HQ (M1)"),
        (61, 15, "#005EB8", 110, "Bangkok"),
        (86, 15, "#005EB8", 110, "Hanoi"),
        (18, 39, "#0E7490", 150, "Frankfurt Hub (M13)"),
    ]
    for hx, hy, col, sz, lbl in hubs:
        ax.scatter([hx], [hy], s=sz, color=col, edgecolor="#FFFFFF", linewidth=1.5, zorder=5)
        ax.text(hx, hy - 3.6, lbl, ha="center", va="top", fontsize=8, fontweight="bold", color="#0B1F3A")

    # Expansion arcs
    ax.annotate("", xy=(74, 12.5), xytext=(78, 36.5), arrowprops=dict(arrowstyle="->", color="#005EB8", lw=2.2))
    ax.annotate("", xy=(20.5, 39), xytext=(75.5, 39), arrowprops=dict(arrowstyle="->", color="#0E7490", lw=1.8, ls="--"))

    ax.text(5, 10, "Schematic corridor network\n(not to geographic scale).", fontsize=7.5, color="#64748B")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("Global Expansion Corridor Network: Track A (ASEAN) -> Track B (Europe)", loc="left", fontsize=9.8, fontweight="bold", color="#0B1F3A", pad=8)
    for sp in ax.spines.values():
        sp.set_edgecolor("#CBD5E1")
    plt.tight_layout()
    p_map = out_dir / "fig_geo_expansion_map.png"
    fig.savefig(p_map, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    outputs["map"] = p_map

    # B. ARR / Cash-Flow Waterfall Bridge (2026 -> 2029 $42M ARR)
    fig, ax = plt.subplots(figsize=(7.6, 4.6), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    labels = ["2026\nBase", "ASEAN\nLighthouse", "ASEAN\nScale-up", "EU SI\nChannel", "Churn /\nFX Adj.", "2029E\nTarget ARR"]
    deltas = [4.5, 11.5, 16.0, 12.5, -2.5, 42.0]
    bottoms = [0.0, 4.5, 16.0, 32.0, 42.0, 0.0]
    heights = [4.5, 11.5, 16.0, 12.5, 2.5, 42.0]
    colors = ["#334E68", "#005EB8", "#005EB8", "#0E7490", "#B91C1C", "#0B1F3A"]

    x = np.arange(len(labels))
    bars = ax.bar(x, heights, bottom=bottoms, color=colors, width=0.56, zorder=3)
    for idx, (b, h, d) in enumerate(zip(bottoms, heights, deltas)):
        y_top = b + h
        txt = f"${d:.1f}M" if idx in (0, 5) else (f"+${d:.1f}M" if d > 0 else f"-${abs(d):.1f}M")
        ax.text(idx, y_top + 1.0, txt, ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=colors[idx])

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5, color="#334E68")
    ax.set_ylabel("Annual Recurring Revenue ($M)", fontsize=9, color="#334E68")
    ax.set_ylim(0, 50)
    ax.grid(axis="y", linestyle="-", alpha=0.22, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_title("2026–2029E Overseas ARR Bridge ($M) [Strategy Model]", loc="left", fontsize=10, fontweight="bold", color="#0B1F3A", pad=8)
    plt.tight_layout()
    p_wf = out_dir / "fig_arr_waterfall.png"
    fig.savefig(p_wf, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    outputs["waterfall"] = p_wf

    # C. 2x2 Strategic Positioning Matrix
    fig, ax = plt.subplots(figsize=(6.4, 4.6), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")
    ax.axhline(50, color="#94A3B8", lw=1.0, ls="--")
    ax.axvline(50, color="#94A3B8", lw=1.0, ls="--")
    ax.add_patch(patches.Rectangle((50, 50), 50, 50, facecolor="#DBEAFE", alpha=0.45))

    peers = [
        (82, 84, 240, "#005EB8", "Our Solution\n(12-Wk Go-Live + EV/3C Pack)"),
        (28, 80, 220, "#64748B", "Tier-1 Global\n(Siemens / SAP)"),
        (45, 42, 140, "#0E7490", "Regional SI\nCustom Dev"),
        (74, 22, 120, "#94A3B8", "Local Low-End\nMES"),
    ]
    for px, py, sz, col, lbl in peers:
        ax.scatter([px], [py], s=sz, color=col, edgecolor="#FFFFFF", linewidth=1.5, zorder=5)
        ax.text(px, py - 9.5, lbl, ha="center", va="top", fontsize=8, fontweight="bold", color="#0B1F3A")

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xlabel("Deployment Speed & TCO Competitiveness  →", fontsize=9, color="#334E68")
    ax.set_ylabel("Vertical Process Depth (EV / 3C)  →", fontsize=9, color="#334E68")
    ax.set_title("Competitive Positioning Matrix (Qualitative Rubric)", loc="left", fontsize=10, fontweight="bold", color="#0B1F3A", pad=8)
    ax.set_xticks([])
    ax.set_yticks([])
    plt.tight_layout()
    p_mat = out_dir / "fig_positioning_matrix.png"
    fig.savefig(p_mat, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)
    outputs["matrix"] = p_mat

    return outputs


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent.parent
    s_out = generate_scientific_visuals(root / "examples" / "01-scientific-research" / "assets")
    b_out = generate_business_visuals(root / "examples" / "02-corporate-strategy" / "assets")
    print("Generated scientific visuals:", list(s_out.keys()))
    print("Generated business visuals:", list(b_out.keys()))
