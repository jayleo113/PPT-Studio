"""Studio v5: Fusing PPT-Studio native SVG->DrawingML with guizang-ppt-skill dual styles & Swiss typography."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.design.styles import get_style
from engine.pptx.svg_adapter import compile_svgs_to_pptx
from engine.rendering.render import render_deck


def _dot_matrix_svg(color: str, opacity: float = 0.16) -> str:
    """Subtle geometric dot-grid texture evoking Swiss / ASCII breathing field."""
    dots = []
    for x in range(860, 1240, 26):
        for y in range(110, 620, 26):
            r = 2.0 if ((x + y) % 52 == 0) else 1.1
            dots.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" fill-opacity="{opacity}"/>')
    return "\n  ".join(dots)


def write_svgs(svg_dir: Path, style_name: str) -> None:
    svg_dir.mkdir(parents=True, exist_ok=True)
    t = get_style(style_name)
    is_swiss = t.family == "swiss"
    cover_bg = t.dark_anchor
    cover_fg = t.dark_ink
    cover_sub = "#D5DEEF" if style_name == "ikb" else "#D6D3CD"
    cover_muted = "#96B0FF" if style_name == "ikb" else "#A8A29E"
    cover_line = "#3B5FCC" if style_name == "ikb" else "#44403C"
    dots_layer = _dot_matrix_svg(cover_fg, 0.22 if is_swiss else 0.12)

    # Slide 1: Full-Bleed Anchor Cover + Geometric Dot Field + Light/Thin Weight Contrast
    s1 = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{cover_bg}"/>
  {dots_layer}
  <text x="64" y="56" font-family="{t.kicker_font}" font-size="11.5" font-weight="bold" letter-spacing="2" fill="{cover_muted}">AI INFRASTRUCTURE  ·  2024–2030E</text>
  <text x="1216" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{cover_muted}">01 / 06</text>

  <text x="64" y="132" font-family="{t.kicker_font}" font-size="12.5" font-weight="bold" letter-spacing="2.5" fill="{cover_sub}">INFRASTRUCTURE RESEARCH · POWER &amp; CAPEX</text>
  <text x="64" y="256" font-family="{t.display_font}" font-size="68" fill="{cover_fg}">全球 AI 算力</text>
  <text x="64" y="346" font-family="{t.display_font}" font-size="68" fill="{cover_fg}">电力与资本拐点</text>

  <line x1="64" y1="452" x2="1216" y2="452" stroke="{cover_line}" stroke-width="1"/>
  <text x="64" y="502" font-family="{t.body_font}" font-size="18.5" fill="{cover_sub}">3–5 年电网并网周期与 130 kW 液冷门槛，正在取代芯片成为算力扩张的首要硬约束</text>

  <text x="64" y="576" font-family="{t.num_font}" font-size="40" fill="{cover_fg}">~$740B</text>
  <text x="64" y="606" font-family="{t.body_font}" font-size="13" fill="{cover_muted}">2026E 四大云厂商 CapEx</text>

  <text x="390" y="576" font-family="{t.num_font}" font-size="40" fill="{cover_fg}">945 TWh</text>
  <text x="390" y="606" font-family="{t.body_font}" font-size="13" fill="{cover_muted}">2030E 全球数据中心用电</text>

  <text x="740" y="576" font-family="{t.num_font}" font-size="40" fill="{cover_fg}">120–132 kW</text>
  <text x="740" y="606" font-family="{t.body_font}" font-size="13" fill="{cover_muted}">GB200 NVL72 单机柜功耗</text>

  <text x="64" y="676" font-family="{t.kicker_font}" font-size="11" fill="{cover_muted}">Sources: IEA Energy &amp; AI (2025/2026) · Amazon/Alphabet/Microsoft/Meta 2026 Guidance · NVIDIA GB200 NVL72</text>
</svg>"""

    # Slide 2: Big-4 CapEx KPI Tower (4-column true-scale vertical towers + right context)
    s2 = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
  <text x="64" y="56" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">HYPERSCALER CAPEX  ·  2024–2026E</text>
  <text x="1216" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">02 / 06</text>

  <text x="64" y="106" font-family="{t.kicker_font}" font-size="12" font-weight="bold" letter-spacing="2" fill="{t.accent_ink}">01 · BIG-4 2026E GUIDANCE</text>
  <text x="64" y="164" font-family="{t.display_font}" font-size="40" fill="{t.ink}">四大云厂商 2026E 合计 ~$740B</text>
  <text x="820" y="138" font-family="{t.body_font}" font-size="14" fill="{t.text_secondary}">较 2024 年（$227B）扩张超 3.2 倍，</text>
  <text x="820" y="162" font-family="{t.body_font}" font-size="14" fill="{t.text_secondary}">支出重心从 GPU 外溢至电网与液冷基建。</text>
  <line x1="64" y1="196" x2="1216" y2="196" stroke="{t.line_subtle}" stroke-width="1"/>

  <!-- 4 True-Scale Towers (Max 220B = 260px) -->
  <text x="64" y="274" font-family="{t.num_font}" font-size="48" fill="{t.accent_display}">$220B</text>
  <text x="64" y="304" font-family="{t.kicker_font}" font-size="14" font-weight="bold" fill="{t.ink}">Amazon 2026E</text>
  <rect x="64" y="330" width="248" height="270" fill="{t.accent}"/>

  <text x="364" y="298" font-family="{t.num_font}" font-size="48" fill="{t.ink}">$200B</text>
  <text x="364" y="328" font-family="{t.kicker_font}" font-size="14" font-weight="bold" fill="{t.text_secondary}">Alphabet 2026E</text>
  <rect x="364" y="355" width="248" height="245" fill="{t.ink}"/>

  <text x="664" y="323" font-family="{t.num_font}" font-size="48" fill="{t.ink}">$180B</text>
  <text x="664" y="353" font-family="{t.kicker_font}" font-size="14" font-weight="bold" fill="{t.text_secondary}">Microsoft 2026E</text>
  <rect x="664" y="379" width="248" height="221" fill="{t.text_secondary}"/>

  <text x="964" y="372" font-family="{t.num_font}" font-size="48" fill="{t.ink}">$140B</text>
  <text x="964" y="402" font-family="{t.kicker_font}" font-size="14" font-weight="bold" fill="{t.text_secondary}">Meta 2026E</text>
  <rect x="964" y="428" width="252" height="172" fill="{t.text_helper}"/>

  <line x1="64" y1="636" x2="1216" y2="636" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="64" y="672" font-family="{t.kicker_font}" font-size="11.5" fill="{t.text_helper}">Source: Company 2026 CapEx Guidance Midpoints (Amazon ~$220B, Alphabet $195–205B, Microsoft $170–190B, Meta $135–145B).</text>
</svg>"""

    # Slide 3: Horizontal Bar Chart (IEA 945 TWh + Grid Queue Lead-Time Mismatch)
    s3 = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
  <text x="64" y="56" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">IEA POWER &amp; GRID  ·  DEMAND VS. LEAD TIME</text>
  <text x="1216" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">03 / 06</text>

  <text x="64" y="106" font-family="{t.kicker_font}" font-size="12" font-weight="bold" letter-spacing="2" fill="{t.accent_ink}">02 · ELECTRICITY TRAJECTORY &amp; QUEUE MISMATCH</text>
  <text x="64" y="164" font-family="{t.display_font}" font-size="40" fill="{t.ink}">2030E 用电翻倍至 ~945 TWh，电网扩容需 3–5 年</text>
  <line x1="64" y1="196" x2="1216" y2="196" stroke="{t.ink}" stroke-width="1.5"/>

  <!-- Section A: Electricity Demand (max 945 = 580px) -->
  <text x="64" y="256" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">2024 全球数据中心用电（占全球 1.5%）</text>
  <rect x="440" y="242" width="255" height="14" fill="{t.text_helper}"/>
  <text x="1216" y="256" text-anchor="end" font-family="{t.num_font}" font-size="22" fill="{t.ink}">415 TWh</text>
  <line x1="64" y1="286" x2="1216" y2="286" stroke="{t.line_subtle}" stroke-width="1"/>

  <text x="64" y="330" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">2026E 全球数据中心用电（占全球 1.8%）</text>
  <rect x="440" y="316" width="307" height="14" fill="{t.ink}"/>
  <text x="1216" y="330" text-anchor="end" font-family="{t.num_font}" font-size="22" fill="{t.ink}">~500 TWh</text>
  <line x1="64" y1="360" x2="1216" y2="360" stroke="{t.line_subtle}" stroke-width="1"/>

  <text x="64" y="404" font-family="{t.body_font}" font-size="15.5" font-weight="bold" fill="{t.accent_ink}">2030E IEA 基准预测（占全球电力 ~3%）</text>
  <rect x="440" y="390" width="580" height="16" fill="{t.accent}"/>
  <text x="1216" y="404" text-anchor="end" font-family="{t.num_font}" font-size="24" font-weight="bold" fill="{t.accent_display}">~945 TWh</text>

  <line x1="64" y1="448" x2="1216" y2="448" stroke="{t.ink}" stroke-width="1.2"/>

  <!-- Section B: Lead Time Mismatch (max 60mo = 580px) -->
  <text x="64" y="504" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">模块化数据中心施工交付周期</text>
  <rect x="440" y="490" width="174" height="14" fill="{t.text_helper}"/>
  <text x="1216" y="504" text-anchor="end" font-family="{t.num_font}" font-size="22" fill="{t.ink}">~18 个月</text>
  <line x1="64" y1="534" x2="1216" y2="534" stroke="{t.line_subtle}" stroke-width="1"/>

  <text x="64" y="578" font-family="{t.body_font}" font-size="15.5" font-weight="bold" fill="{t.accent_ink}">高压变电站与主干电网并网排队</text>
  <rect x="440" y="564" width="580" height="16" fill="{t.accent}"/>
  <text x="1216" y="578" text-anchor="end" font-family="{t.num_font}" font-size="24" font-weight="bold" fill="{t.accent_display}">36–60 个月</text>

  <line x1="64" y1="636" x2="1216" y2="636" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="64" y="672" font-family="{t.kicker_font}" font-size="11.5" fill="{t.text_helper}">Source: International Energy Agency (IEA) Energy &amp; AI Report; 2030 incremental demand roughly equals Japan's total annual electricity use.</text>
</svg>"""

    # Slide 4: Tech Spec Sheet (3 Mega KPIs + 3-column Hairline Architecture Breakdown)
    s4 = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
  <text x="64" y="56" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">THERMAL WALL  ·  NVIDIA GB200 NVL72</text>
  <text x="1216" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">04 / 06</text>

  <text x="64" y="106" font-family="{t.kicker_font}" font-size="12" font-weight="bold" letter-spacing="2" fill="{t.accent_ink}">03 · RACK POWER DENSITY &amp; DLC</text>
  <text x="64" y="164" font-family="{t.display_font}" font-size="40" fill="{t.ink}">GB200 NVL72 跨过 40 kW 纯风冷物理极限</text>
  <line x1="64" y1="196" x2="1216" y2="196" stroke="{t.ink}" stroke-width="2"/>

  <!-- 3 Mega KPIs -->
  <text x="64" y="236" font-family="{t.kicker_font}" font-size="12" letter-spacing="1.5" fill="{t.text_helper}">MAX RACK POWER</text>
  <text x="64" y="316" font-family="{t.num_font}" font-size="68" fill="{t.accent_display}">132 kW</text>
  <text x="64" y="352" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">较 H100 风冷上限（40 kW）跃迁 3×</text>

  <line x1="448" y1="216" x2="448" y2="370" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="476" y="236" font-family="{t.kicker_font}" font-size="12" letter-spacing="1.5" fill="{t.text_helper}">RACK WEIGHT</text>
  <text x="476" y="316" font-family="{t.num_font}" font-size="68" fill="{t.ink}">1.36 t</text>
  <text x="476" y="352" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">单机柜超重，需混凝土楼板加固</text>

  <line x1="832" y1="216" x2="832" y2="370" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="860" y="236" font-family="{t.kicker_font}" font-size="12" letter-spacing="1.5" fill="{t.text_helper}">DLC TARGET PUE</text>
  <text x="860" y="316" font-family="{t.num_font}" font-size="68" fill="{t.ink}">1.10–1.20</text>
  <text x="860" y="352" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">传统风冷为 1.50–1.60，寄生功耗大幅下降</text>

  <line x1="64" y1="392" x2="1216" y2="392" stroke="{t.line_subtle}" stroke-width="1"/>

  <!-- 3 Bottom Architecture Columns -->
  <line x1="64" y1="456" x2="420" y2="456" stroke="{t.line}" stroke-width="1"/>
  <text x="64" y="486" font-family="{t.kicker_font}" font-size="12.5" font-weight="bold" letter-spacing="1.5" fill="{t.text_helper}">LEGACY AIR · 5–10 KW</text>
  <text x="64" y="522" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">标准架空地板送风，PUE 1.50–1.60，</text>
  <text x="64" y="548" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">风扇寄生功耗高，无法承接高密 AI。</text>

  <line x1="462" y1="456" x2="818" y2="456" stroke="{t.line}" stroke-width="1"/>
  <text x="462" y="486" font-family="{t.kicker_font}" font-size="12.5" font-weight="bold" letter-spacing="1.5" fill="{t.text_helper}">HIGH-DENSITY AIR · UP TO 40 KW</text>
  <text x="462" y="522" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">冷通道封闭与高风量送风已逼近</text>
  <text x="462" y="548" font-family="{t.body_font}" font-size="15" fill="{t.text_secondary}">纯风冷热密度物理上限。</text>

  <line x1="860" y1="456" x2="1216" y2="456" stroke="{t.accent}" stroke-width="2.5"/>
  <text x="860" y="486" font-family="{t.kicker_font}" font-size="12.5" font-weight="bold" letter-spacing="1.5" fill="{t.accent_ink}">DIRECT LIQUID COOLING · 120–132 KW</text>
  <text x="860" y="522" font-family="{t.body_font}" font-size="15" fill="{t.ink}">1,200W 芯片冷板 + 250kW+ 机柜内</text>
  <text x="860" y="548" font-family="{t.body_font}" font-size="15" fill="{t.ink}">CDU 闭环换热，成为新建智算标配。</text>

  <line x1="64" y1="636" x2="1216" y2="636" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="64" y="672" font-family="{t.kicker_font}" font-size="11.5" fill="{t.text_helper}">Source: NVIDIA GB200 NVL72 (36 Grace CPUs + 72 B200 GPUs) &amp; Supermicro CDU Engineering Specifications.</text>
</svg>"""

    # Slide 5: Duo Compare (Two-Column Swiss Grid + Center Hairline)
    s5 = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
  <text x="64" y="56" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">SPATIAL BIFURCATION  ·  TRAINING VS. INFERENCE</text>
  <text x="1216" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">05 / 06</text>

  <text x="64" y="106" font-family="{t.kicker_font}" font-size="12" font-weight="bold" letter-spacing="2" fill="{t.accent_ink}">04 · WORKLOAD ARCHITECTURE SPLIT</text>
  <text x="64" y="164" font-family="{t.display_font}" font-size="40" fill="{t.ink}">算力选址分化：训练追逐低电价，推理贴近延迟圈</text>
  <line x1="64" y1="196" x2="1216" y2="196" stroke="{t.line_subtle}" stroke-width="1"/>

  <line x1="640" y1="220" x2="640" y2="604" stroke="{t.line}" stroke-width="1"/>

  <!-- Left Half -->
  <text x="64" y="256" font-family="{t.kicker_font}" font-size="12.5" font-weight="bold" letter-spacing="1.5" fill="{t.accent_ink}">01 · ENERGY-FIRST TRAINING</text>
  <text x="64" y="318" font-family="{t.display_font}" font-size="42" fill="{t.ink}">训练大基地集约化</text>
  <text x="64" y="370" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">对端到端网络延迟不敏感，优先布局北欧水电、</text>
  <text x="64" y="398" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">北美核电重启带及中国西算绿电枢纽，按 132 kW</text>
  <text x="64" y="426" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">液冷与 1.15 PUE 原生建设。</text>

  <line x1="64" y1="484" x2="580" y2="484" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="64" y="544" font-family="{t.num_font}" font-size="40" fill="{t.accent_display}">100–500 MW</text>
  <text x="64" y="576" font-family="{t.body_font}" font-size="13.5" fill="{t.text_helper}">单体园区并网规模</text>

  <text x="348" y="544" font-family="{t.num_font}" font-size="40" fill="{t.ink}">&lt;$0.04/kWh</text>
  <text x="348" y="576" font-family="{t.body_font}" font-size="13.5" fill="{t.text_helper}">长期清洁电力 PPA 目标</text>

  <!-- Right Half -->
  <text x="692" y="256" font-family="{t.kicker_font}" font-size="12.5" font-weight="bold" letter-spacing="1.5" fill="{t.text_secondary}">02 · LATENCY-FIRST INFERENCE</text>
  <text x="692" y="318" font-family="{t.display_font}" font-size="42" fill="{t.ink}">一线城市边缘推理</text>
  <text x="692" y="370" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">贴近美东、伦敦、东京、北上广深等核心集群，</text>
  <text x="692" y="398" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">用机柜级 CDU 改造存量风冷机房，绕开漫长的</text>
  <text x="692" y="426" font-family="{t.body_font}" font-size="15.5" fill="{t.text_secondary}">新增主干电网并网审批。</text>

  <line x1="692" y1="484" x2="1216" y2="484" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="692" y="544" font-family="{t.num_font}" font-size="40" fill="{t.ink}">&lt;20 ms</text>
  <text x="692" y="576" font-family="{t.body_font}" font-size="13.5" fill="{t.text_helper}">实时 Agent 交互延迟 SLA</text>

  <text x="932" y="544" font-family="{t.num_font}" font-size="40" fill="{t.accent_display}">2–3× CDU</text>
  <text x="932" y="576" font-family="{t.body_font}" font-size="13.5" fill="{t.text_helper}">存量风冷机房改造密度</text>

  <line x1="64" y1="636" x2="1216" y2="636" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="64" y="672" font-family="{t.kicker_font}" font-size="11.5" fill="{t.text_helper}">Analytical synthesis based on IEA grid interconnection timelines and hyperscale AI deployment patterns.</text>
</svg>"""

    # Slide 6: Split Closing Manifesto (Left Accent Anchor + Dot Matrix / Right Paper Takeaways)
    dots_left = "\n  ".join(
        f'<circle cx="{x}" cy="{y}" r="1.5" fill="{cover_fg}" fill-opacity="0.16"/>'
        for x in range(48, 560, 28)
        for y in range(110, 620, 28)
    )
    s6 = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="{t.paper}"/>
  <rect x="0" y="0" width="600" height="720" fill="{cover_bg}"/>
  {dots_left}

  <text x="52" y="56" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{cover_muted}">06 / 06</text>
  <text x="548" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{cover_muted}">CLOSING</text>

  <text x="52" y="210" font-family="{t.kicker_font}" font-size="12" font-weight="bold" letter-spacing="2.5" fill="{cover_sub}">INVESTMENT THESIS</text>
  <text x="52" y="294" font-family="{t.display_font}" font-size="56" fill="{cover_fg}">Power first.</text>
  <text x="52" y="366" font-family="{t.display_font}" font-size="56" fill="{cover_fg}">Liquid ready.</text>
  <text x="52" y="428" font-family="{t.body_font}" font-size="16" fill="{cover_sub}">优先锁定“并网指标 + 液冷就绪”的算力基建资产。</text>

  <line x1="52" y1="628" x2="548" y2="628" stroke="{cover_line}" stroke-width="1"/>
  <text x="52" y="666" font-family="{t.kicker_font}" font-size="11" fill="{cover_muted}">PPT-Studio v5 · Style: {t.name} ({t.family})</text>
  <text x="548" y="666" text-anchor="end" font-family="{t.kicker_font}" font-size="11" fill="{cover_muted}">26.11.30</text>

  <!-- Right Paper Half -->
  <text x="656" y="56" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">RECOMMENDATIONS</text>
  <text x="1224" y="56" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" letter-spacing="1.5" fill="{t.text_helper}">03 ACTIONS</text>

  <line x1="656" y1="120" x2="1224" y2="120" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="656" y="182" font-family="{t.num_font}" font-size="44" fill="{t.ink}">01</text>
  <text x="736" y="170" font-family="{t.body_font}" font-size="20" font-weight="bold" fill="{t.ink}">电力接入先于土地尽调</text>
  <text x="736" y="202" font-family="{t.body_font}" font-size="14.5" fill="{t.text_secondary}">将 110kV+ 变电站批文与长期清洁电力 PPA 作为前置条件，</text>
  <text x="736" y="226" font-family="{t.body_font}" font-size="14.5" fill="{t.text_secondary}">规避 3–5 年主干电网并网排队。</text>

  <line x1="656" y1="280" x2="1224" y2="280" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="656" y="342" font-family="{t.num_font}" font-size="44" fill="{t.ink}">02</text>
  <text x="736" y="330" font-family="{t.body_font}" font-size="20" font-weight="bold" fill="{t.ink}">新建训练园区标配 130kW+ 直接液冷</text>
  <text x="736" y="362" font-family="{t.body_font}" font-size="14.5" fill="{t.text_secondary}">按 1.36 吨承重与 250kW+ CDU 管网标准建设，</text>
  <text x="736" y="386" font-family="{t.body_font}" font-size="14.5" fill="{t.text_secondary}">目标将园区 PUE 压降至 1.10–1.20。</text>

  <line x1="656" y1="440" x2="1224" y2="440" stroke="{t.line_subtle}" stroke-width="1"/>
  <text x="656" y="502" font-family="{t.num_font}" font-size="44" fill="{t.accent_ink}">03</text>
  <text x="736" y="490" font-family="{t.body_font}" font-size="20" font-weight="bold" fill="{t.accent_ink}">训练与推理产能分层配置</text>
  <text x="736" y="522" font-family="{t.body_font}" font-size="14.5" fill="{t.text_secondary}">训练向 &lt;$0.04/kWh 绿电枢纽集中，一线城市存量机房</text>
  <text x="736" y="546" font-family="{t.body_font}" font-size="14.5" fill="{t.text_secondary}">通过局部 CDU 改造承接低延迟推理。</text>
  <line x1="656" y1="594" x2="1224" y2="594" stroke="{t.accent}" stroke-width="2.5"/>

  <text x="1224" y="666" text-anchor="end" font-family="{t.kicker_font}" font-size="11.5" fill="{t.text_helper}">→ 完 · END OF FIELD NOTE</text>
</svg>"""

    for idx, content in enumerate([s1, s2, s3, s4, s5, s6], start=1):
        (svg_dir / f"slide_{idx:02d}.svg").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--style", default="ikb", help="Style name from engine/design/styles.py")
    args = parser.parse_args()

    out_dir = ROOT / "benchmarks" / "ai-datacenter-2026" / "outputs" / f"studio-v5-{args.style}"
    svg_dir = out_dir / "svg"
    write_svgs(svg_dir, args.style)

    out_pptx = out_dir / f"ai-datacenter-v5-{args.style}.pptx"
    comp = compile_svgs_to_pptx(out_dir, svg_subdir="svg", out_pptx=out_pptx, primary_language="zh-CN")
    print("Style:", args.style, "Compile:", comp["status"])
    ren = render_deck(out_pptx, out_dir / "previews", prefer_com=True)
    print("Render:", ren.get("renderer"), "slides:", ren.get("slide_count"))
