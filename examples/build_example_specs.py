"""Build argument_brief.json, storyboard.json, sources.md, and deck_spec.json for all 3 Phase 3 decks."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _save_bundle(folder: Path, argument_brief: dict, storyboard: list[dict], deck_spec: dict, sources_md: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "argument_brief.json").write_text(json.dumps(argument_brief, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "storyboard.json").write_text(json.dumps(storyboard, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "deck_spec.json").write_text(json.dumps(deck_spec, indent=2, ensure_ascii=False), encoding="utf-8")
    (folder / "sources.md").write_text(sources_md, encoding="utf-8")


# ============================================================================
# 1. FLASHSPARSE-128K (Scientific Argumentation)
# ============================================================================

def build_scientific_deck() -> None:
    folder = ROOT / "examples" / "01-scientific-research"
    argument_brief = {
        "deck_type": "scientific-research",
        "audience": "系统与机器学习研究评审委员会、推理引擎架构师",
        "core_decision_or_takeaway": "在 128K 上下文模拟基准下，动态块级稀疏注意力可将 Prefill 延迟降低 3.4×，同时 RULER 128K 得分为 85.9（稠密基线 86.2，5 组种子 p = 0.41）；序列 <8K 或高熵检索需回退稠密路径。",
        "supporting_pillars": [
            "瓶颈定位：128K Dense Decode 算术强度仅 18.4 FLOP/B，且 82.3% KV 块权重 < 1e-4",
            "机制设计：64-token 块摘要 + SRAM 内 Top-k 路由掩码跳过 82% HBM 读取",
            "模拟实验与边界：H100 Roofline 算术强度升至 165 FLOP/B，Top-k 18% 取得 85.9 分，明确 <8K 与高熵回退条件",
        ],
    }

    storyboard = [
        {"slide": 1, "title": "FlashSparse-128K：动态块路由长上下文稀疏注意力", "question_answered": "本报告研究什么问题与数据范围是什么？", "evidence_source": "模拟基准声明（8× H100 SXM, Llama-3.1-70B 配置）", "narrative_role": "确立研究主题与模拟基准边界", "layout_rationale": "科研封面左色带 + 范围声明"},
        {"slide": 2, "title": "128K 推理受限于 KV-Cache 带宽与注意力冗余", "question_answered": "为什么现有长上下文推理需要稀疏化？", "evidence_source": "18.4 FLOP/B 访存比与 82.3% 低权重 KV 块分布 [模拟基准]", "narrative_role": "建立性能瓶颈与设计约束", "layout_rationale": "左侧核心瓶颈指标 + 右侧三条设计约束"},
        {"slide": 3, "title": "块级路由与 SRAM 收集跳过 82% 无效 KV 读取", "question_answered": "算法如何动态识别并跳过无效 KV 块？", "evidence_source": "32×32 因果稀疏热力图与张量流示意图", "narrative_role": "阐明核心机制与 2.1% 摘要开销", "layout_rationale": "Nature 双面板（Panel a 热力图 + Panel b 张量流）"},
        {"slide": 4, "title": "模拟基准：128K Prefill 延迟较稠密基线降低 3.4×", "question_answered": "动态块路由在不同序列长度下带来多大加速？", "evidence_source": "8K–128K Prefill 延迟对比 [模拟基准]", "narrative_role": "给出端到端吞吐实验证据", "layout_rationale": "左侧原生柱状图 + 右侧拐点归因"},
        {"slide": 5, "title": "模拟 Roofline：算术强度由 18 升至 165 FLOP/B", "question_answered": "加速的硬件根因是什么？", "evidence_source": "H100 SXM Roofline 模型 [模拟基准]", "narrative_role": "从硬件访存角度解释加速来源", "layout_rationale": "左侧 Roofline 图 + 右侧硬件效率说明"},
        {"slide": 6, "title": "模拟消融：Top-k 18% 取得 85.9 分与 3.40× 加速", "question_answered": "保留多少 KV 块能在精度与速度间取得平衡？", "evidence_source": "RULER / LongBench 模拟消融对比表", "narrative_role": "确定 18% 阈值及统计检验结果", "layout_rationale": "原生数据对比表 + 底部 p=0.41 说明"},
        {"slide": 7, "title": "层间稀疏度呈“浅层稠密、深层稀疏”分布", "question_answered": "各 Transformer 层的稀疏需求是否一致？", "evidence_source": "L1–L80 层所需活跃 KV 比例模拟曲线", "narrative_role": "揭示层级规律并指导预算分配", "layout_rationale": "全宽原生折线图 + 底部架构启示"},
        {"slide": 8, "title": "适用边界：短序列（<8K）与高熵检索回退稠密路径", "question_answered": "该方法在什么条件下失效或退化？", "evidence_source": "回退阈值分析与 SM90/SM80 架构差异", "narrative_role": "诚实界定失效条件与硬件限制", "layout_rationale": "双栏对称对比（回退触发条件 vs 硬件约束）"},
        {"slide": 9, "title": "分页 KV 调度集成设计与模拟开销估算", "question_answered": "如何接入现有 PagedAttention 推理框架？", "evidence_source": "三层集成模块设计与模拟开销表", "narrative_role": "给出可落地的工程接口方案", "layout_rationale": "原生集成表 + 模拟端到端预期"},
        {"slide": 10, "title": "模拟结论：RULER 128K 达 85.9（基线 86.2）", "question_answered": "本项模拟研究可以得出哪些有证据支撑的结论？", "evidence_source": "模拟消融表、Roofline 与 5 组种子检验（p=0.41）", "narrative_role": "收束全文并明确后续验证方向", "layout_rationale": "深色收束页 + 三条定量结论"},
    ]

    slides = [
        {
            "background": "background",
            "notes": "本演示文稿为基于 8× NVIDIA H100 SXM 硬件参数与 Llama-3.1-70B 结构的模拟基准研究案例，旨在验证长上下文动态块稀疏注意力的机制表达与科研汇报规范。",
            "elements": [
                {"type": "shape", "shape": "rect", "x": 0.0, "y": 0.0, "w": 0.22, "h": 7.5, "fill": "accent"},
                {"type": "text", "x": 0.85, "y": 1.1, "w": 11.2, "h": 0.4, "text": "SYSTEMS & ML TECHNICAL REPORT  ·  SIMULATED BENCHMARK", "fontRole": "mono", "fontSize": 11, "bold": True, "color": "accent"},
                {"type": "text", "x": 0.85, "y": 1.75, "w": 11.4, "h": 1.6, "text": "FlashSparse-128K：动态块路由长上下文稀疏注意力", "fontRole": "heading", "fontSize": 33, "bold": True, "color": "text_primary"},
                {"type": "text", "x": 0.85, "y": 3.55, "w": 10.8, "h": 0.9, "text": "围绕 128K 推理访存瓶颈、块级路由机制、模拟加速与失效边界的技术汇报", "fontRole": "body", "fontSize": 15, "color": "text_secondary"},
                {"type": "line", "x": 0.85, "y": 5.3, "w": 11.4, "h": 0, "color": "border", "width": 1.0},
                {"type": "text", "x": 0.85, "y": 5.55, "w": 11.4, "h": 0.6, "text": "数据口径：全篇实验数值均为模拟基准（Simulated Benchmark, 8× H100 SXM, BF16, L=131,072）", "fontRole": "body", "fontSize": 11, "color": "text_muted"},
            ],
        },
        {
            "background": "background",
            "notes": "H100 SXM FP16 Tensor Core 峰值为 989 TFLOP/s，HBM3 带宽 3.35 TB/s，屋脊点为 295.2 FLOP/Byte。128K Dense Decode 算术强度仅 18.4 FLOP/B，93% 以上时间耗费在 KV-Cache 搬运。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "128K 推理受限于 KV-Cache 带宽与注意力冗余", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.15, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {"type": "text", "x": 0.65, "y": 1.45, "w": 3.6, "h": 0.9, "text": "18.4 FLOP/B", "fontRole": "mono", "fontSize": 34, "bold": True, "color": "accent"},
                {"type": "text", "x": 0.65, "y": 2.35, "w": 3.6, "h": 0.95, "text": "Dense Decode 算术强度远低于 H100 屋脊点（295 FLOP/B），处于访存受限区。", "fontRole": "body", "fontSize": 12, "color": "text_secondary"},
                {"type": "text", "x": 0.65, "y": 3.55, "w": 3.6, "h": 0.9, "text": "82.3%", "fontRole": "mono", "fontSize": 34, "bold": True, "color": "accent_secondary"},
                {"type": "text", "x": 0.65, "y": 4.45, "w": 3.6, "h": 0.95, "text": "模拟统计显示 128K 注意力矩阵中 82.3% KV 块权重低于 1e-4。", "fontRole": "body", "fontSize": 12, "color": "text_secondary"},
                {"type": "shape", "shape": "rect", "x": 4.65, "y": 1.45, "w": 8.0, "h": 4.7, "fill": "surface", "line": "border", "lineWidth": 0.8},
                {"type": "text", "x": 4.95, "y": 1.7, "w": 7.4, "h": 0.45, "text": "核心约束与设计目标", "fontRole": "heading", "fontSize": 15, "bold": True, "color": "text_primary"},
                {"type": "text", "x": 4.95, "y": 2.3, "w": 7.4, "h": 3.5, "text": "1. 静态滑窗会丢弃远距离关键信息（模拟 RULER 下降 19.4 pt）。\n\n2. 稀疏模式随 Query 动态变化，需在线路由而非离线剪枝。\n\n3. 路由阶段耗时必须低于总 Kernel 时间的 4%，避免抵消带宽收益。", "fontRole": "body", "fontSize": 13, "lineSpacing": 1.35, "color": "text_secondary"},
                {"type": "text", "x": 0.65, "y": 6.85, "w": 12.0, "h": 0.35, "text": "Source: Simulated profiling on Llama-3.1-70B topology, BF16, L = 131,072.", "fontRole": "body", "fontSize": 9.5, "color": "text_muted"},
            ],
        },
        {
            "background": "background",
            "notes": "每个 64-token KV 块仅维护均值与极值包络摘要 K_env（额外显存占用 2.1%）。Query 块进入 SRAM 后先与 K_env 计算近似相关性并生成 Top-k 位掩码 M_i，再仅从 HBM 拉取活跃块执行融合 FlashAttention。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "块级路由与 SRAM 收集跳过 82% 无效 KV 读取", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {"type": "image", "path": "assets/fig_attention_mechanism_v2.png", "x": 0.65, "y": 1.3, "w": 12.0, "h": 5.01, "sizing": {"type": "contain", "w": 12.0, "h": 5.01}},
                {"type": "text", "x": 0.65, "y": 6.42, "w": 12.0, "h": 0.65, "text": "Panel a：Sink + 局部滑窗 + 动态 Top-k 块分布；Panel b：Q_i 与包络摘要 K_env 在 SRAM 内生成掩码 M_i [模拟机制图]。", "fontRole": "body", "fontSize": 11, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "在 8K 短序列下，由于路由与索引构建存在固定开销，FlashSparse 与稠密基线接近（36ms vs 42ms）。超过 64K 后，HBM 搬运缩减成为主导因素，128K Prefill 延迟由 3,420ms 降至 1,005ms。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "模拟基准：128K Prefill 延迟较稠密基线降低 3.4×", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {
                    "type": "chart",
                    "chartType": "bar",
                    "title": "a  Simulated Prefill Latency across Context Lengths (ms)",
                    "x": 0.65,
                    "y": 1.4,
                    "w": 7.4,
                    "h": 4.9,
                    "labels": ["8K", "32K", "64K", "128K"],
                    "series": [
                        {"name": "Dense FlashAttn-2", "values": [42, 245, 890, 3420]},
                        {"name": "Static Sink+Window", "values": [38, 160, 410, 1280]},
                        {"name": "FlashSparse-128K", "values": [36, 138, 325, 1005]},
                    ],
                    "colors": ["text_muted", "accent_secondary", "accent"],
                },
                {"type": "shape", "shape": "rect", "x": 8.35, "y": 1.4, "w": 4.3, "h": 4.9, "fill": "surface", "line": "border", "lineWidth": 0.8},
                {"type": "text", "x": 8.6, "y": 1.65, "w": 3.8, "h": 0.45, "text": "延迟变化归因 [模拟基准]", "fontRole": "heading", "fontSize": 14.5, "bold": True, "color": "text_primary"},
                {"type": "text", "x": 8.6, "y": 2.25, "w": 3.8, "h": 3.8, "text": "• 8K 区间：路由固定开销占比较高，加速比仅 1.16×。\n\n• 64K 拐点：KV 块跳过带来的 HBM 带宽节省开始主导总耗时。\n\n• 128K 满载：模拟 TTFT 从 3.42s 降至 1.01s，缓解长文档首字延迟。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.35, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "算术强度从 18 升至 165 FLOP/Byte 后，有效算力利用率（MFU）从 6.1% 提升至 52.6%。同时将稀疏索引预加载至 Shared Memory，降低 Warp 分支发散。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "模拟 Roofline：算术强度由 18 升至 165 FLOP/B", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {"type": "image", "path": "assets/fig_roofline_v2.png", "x": 0.65, "y": 1.4, "w": 7.1, "h": 4.88, "sizing": {"type": "contain", "w": 7.1, "h": 4.88}},
                {"type": "text", "x": 8.05, "y": 1.5, "w": 4.6, "h": 0.45, "text": "硬件效率模拟结果", "fontRole": "heading", "fontSize": 15, "bold": True, "color": "accent"},
                {"type": "text", "x": 8.05, "y": 2.1, "w": 4.6, "h": 4.0, "text": "1. 模拟 MFU 由 6.1% 提升至 52.6%，大幅脱离深访存瓶颈区。\n\n2. Tile 索引预加载至 Shared Memory，减少非连续访存引起的 Warp 停顿。\n\n3. 单位请求 HBM 流量下降 68%，提升单卡并发上限。", "fontRole": "body", "fontSize": 12.5, "lineSpacing": 1.35, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "消融实验对比了 12% 与 18% 两种 Top-k 保留比例。12% 虽达 3.85× 加速，但在 RULER 128K 下降 3.5 分；18% 在 5 组随机种子下与稠密基线分差 -0.3 分（双侧 t 检验 p=0.41）。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "模拟消融：Top-k 18% 取得 85.9 分与 3.40× 加速", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {
                    "type": "table",
                    "x": 0.65,
                    "y": 1.45,
                    "w": 12.0,
                    "colW": [3.2, 1.8, 1.8, 1.8, 1.7, 1.7],
                    "zebraFill": "surface",
                    "rows": [
                        ["Method / Config [Simulated]", "Retained KV", "RULER 64K", "RULER 128K", "LongBench", "Speedup"],
                        ["Dense FlashAttention-2", "100%", "91.4", "86.2", "48.7", "1.00×"],
                        ["StreamingLLM (Sink+4K)", "6.2%", "64.8", "51.3", "39.1", "4.10×"],
                        ["H2O Heavy-Hitter", "20.0%", "84.1", "76.5", "45.8", "2.35×"],
                        ["FlashSparse (Top-k 12%)", "12.0%", "88.9", "82.7", "47.4", "3.85×"],
                        ["FlashSparse (Top-k 18%, Ours)", "18.0%", "91.2", "85.9", "48.6", "3.40×"],
                    ],
                },
                {"type": "text", "x": 0.65, "y": 5.35, "w": 12.0, "h": 1.1, "text": "统计边界说明：在 5 组随机种子与 13 项 RULER 子任务模拟评估中，Top-k 18%（85.9）与稠密基线（86.2）差值为 -0.3 pt（p = 0.41，当前样本量下未见统计显著退化，尚待真机全量验证）。", "fontRole": "body", "fontSize": 12, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "浅层（L1–L8）承担局部语法与跨段对齐，需要 40%–62% 活跃 KV；深层（L24–L80）注意力高度聚焦于少数关键实体，14%–18% 即可覆盖 99% 注意力质量。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "层间稀疏度呈“浅层稠密、深层稀疏”分布", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {
                    "type": "chart",
                    "chartType": "line",
                    "title": "Simulated Active KV Tile Ratio across Layers (%)",
                    "x": 0.65,
                    "y": 1.4,
                    "w": 12.0,
                    "h": 4.4,
                    "labels": ["L1", "L8", "L16", "L24", "L32", "L40", "L48", "L56", "L64", "L72", "L80"],
                    "series": [
                        {"name": "Required Active KV (%) for 99% Mass", "values": [62, 41, 29, 22, 18, 16, 15, 14, 15, 17, 19]},
                        {"name": "Uniform Budget Baseline (%)", "values": [18, 18, 18, 18, 18, 18, 18, 18, 18, 18, 18]},
                    ],
                    "colors": ["accent", "accent_secondary"],
                },
                {"type": "text", "x": 0.65, "y": 6.05, "w": 12.0, "h": 0.8, "text": "分层预算启示：前 8 层分配 40%–60% 预算、第 24–80 层收缩至 14%–18%，可在总显存不变下提升多跳推理稳健性 [模拟基准]。", "fontRole": "body", "fontSize": 12, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "任何稀疏注意力都不能覆盖所有分布。当输入为无结构随机密码本或序列长度 <8K 时，路由要么无法节省带宽，要么会错失均匀分布的关键 Token，必须设置自动熵值门控回退至稠密路径。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "适用边界：短序列（<8K）与高熵检索回退稠密路径", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {"type": "text", "x": 0.65, "y": 1.5, "w": 5.7, "h": 0.45, "text": "01  自动回退稠密路径的触发条件", "fontRole": "heading", "fontSize": 15, "bold": True, "color": "accent_secondary"},
                {"type": "text", "x": 0.65, "y": 2.05, "w": 5.7, "h": 4.2, "text": "• 序列长度 < 8K：块路由调度耗时接近直接计算，触发长度阈值回退标准 FlashAttention-2。\n\n• 高熵均匀分布（如随机密码本检索）：Router 检测到注意力熵超阈值时，动态将保留比例放宽至 45% 或回退稠密。", "fontRole": "body", "fontSize": 12.5, "lineSpacing": 1.38, "color": "text_secondary"},
                {"type": "line", "x": 6.65, "y": 1.5, "w": 0.01, "h": 4.8, "color": "border", "width": 1.0},
                {"type": "text", "x": 6.95, "y": 1.5, "w": 5.7, "h": 0.45, "text": "02  硬件与批处理约束", "fontRole": "heading", "fontSize": 15, "bold": True, "color": "accent"},
                {"type": "text", "x": 6.95, "y": 2.05, "w": 5.7, "h": 4.2, "text": "• 依赖 Hopper (SM90) TMA 异步拷贝实现 3.4× 加速；在 Ampere (A100) 上模拟加速比降至 2.1×。\n\n• 异构批处理需按批内最大序列长度对齐 Tile 表，引入约 5% 填充开销。", "fontRole": "body", "fontSize": 12.5, "lineSpacing": 1.38, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "系统接口设计复用现有 PagedAttention 物理页分配器，不改变上层模型权重格式。当前所有开销指标均为基于 Kernel 周期模型的估算值。",
            "elements": [
                {"type": "text", "x": 0.65, "y": 0.45, "w": 12.0, "h": 0.65, "text": "分页 KV 调度集成设计与模拟开销估算", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.65, "y": 1.12, "w": 12.0, "h": 0, "color": "border", "width": 0.8},
                {
                    "type": "table",
                    "x": 0.65,
                    "y": 1.55,
                    "w": 12.0,
                    "colW": [2.8, 4.6, 4.6],
                    "zebraFill": "surface",
                    "rows": [
                        ["Integration Module", "Design Specification", "Estimated Overhead [Simulated]"],
                        ["KV Page Allocator", "Reuse 64-token physical pages + 1 summary page", "+2.1% VRAM"],
                        ["Router Kernel", "Fused Triton / CUTLASS epilogue in FP16", "0.038 ms / layer"],
                        ["Fallback Guard", "Entropy gate -> Dense FlashAttention-2", "< 0.5% latency jitter"],
                    ],
                },
                {"type": "text", "x": 0.65, "y": 4.7, "w": 12.0, "h": 1.5, "text": "集成路径说明：通过扩展 PagedAttention 页表元数据即可接入 vLLM / SGLang 调度器；真实集群 P99 延迟与吞吐收益需在下一阶段真机压测中确认。", "fontRole": "body", "fontSize": 13, "lineSpacing": 1.4, "color": "text_primary"},
            ],
        },
        {
            "background": "dark_band",
            "notes": "结论严格限定在模拟基准范围内：Top-k 18% 取得 85.9（基线 86.2），p=0.41 说明在 5 组种子下未观测到显著退化，但仍需真机长上下文基准与极端分布测试。",
            "elements": [
                {"type": "text", "x": 0.85, "y": 1.0, "w": 11.4, "h": 0.45, "text": "CONCLUSION & VERIFICATION PLAN", "fontRole": "mono", "fontSize": 11, "bold": True, "color": "#60A5FA"},
                {"type": "text", "x": 0.85, "y": 1.6, "w": 11.4, "h": 1.0, "text": "模拟结论：RULER 128K 达 85.9（基线 86.2）", "fontRole": "heading", "fontSize": 28, "bold": True, "color": "#FFFFFF"},
                {"type": "line", "x": 0.85, "y": 2.85, "w": 11.4, "h": 0, "color": "#334155", "width": 1.0},
                {"type": "text", "x": 0.85, "y": 3.25, "w": 11.4, "h": 2.8, "text": "1. 模拟精度与统计边界：Top-k 18% 在 RULER 128K 得分为 85.9（稠密基线 86.2），5 组种子检验 p = 0.41（未见统计显著退化，尚不能等同于等效或无差异）。\n2. 模拟加速来源：算术强度由 18 升至 165 FLOP/B，128K Prefill 延迟降低 3.4×。\n3. 下一步验证：在 8× H100 真机集群完成端到端长上下文压测与高熵回退门控校准。", "fontRole": "body", "fontSize": 14, "lineSpacing": 1.45, "color": "#E2E8F0"},
            ],
        },
    ]

    deck_spec = {"meta": {"title": "FlashSparse-128K Technical Report", "author": "PPT-Studio"}, "slides": slides}
    sources = "# Sources & Provenance (Example 01)\n- **Simulated Benchmark Notice**: All latency, roofline, and RULER/LongBench figures are simulated benchmark data calibrated to 8× H100 SXM (BF16, L=131,072) for architecture demonstration.\n- `assets/fig_attention_mechanism_v2.png` & `assets/fig_roofline_v2.png`: Generated via `engine/assets/visual_engine.py`.\n"
    _save_bundle(folder, argument_brief, storyboard, deck_spec, sources)


# ============================================================================
# 2. INDUSTRIAL GLOBAL STRATEGY (Board Decision)
# ============================================================================

def build_corporate_deck() -> None:
    folder = ROOT / "examples" / "02-corporate-strategy"
    argument_brief = {
        "deck_type": "board-strategy-decision",
        "audience": "公司董事会与投资决策委员会",
        "core_decision_or_takeaway": "批准 2027 财年 $12M 出海专项预算（分两期各 $6M），采用“先东盟直营灯塔、后欧洲 SI 合规切入”路线，2029E 实现 $42.0M ARR；M6 复核 6 家灯塔签约与 <=14 周交付及 NPS>=50 后解锁第二期 $6M。",
        "supporting_pillars": [
            "市场优先级：东盟离散制造 MES 增速 18.6% CAGR，中资出海建厂提供 4–6 个月短决策窗口",
            "竞争壁垒：42 套 EV/3C 工艺包 + 10–14 周交付，较国际巨头具备 40%–50% TCO 优势",
            "财务与分期门控：2029E 期末 ARR $42.0M 中东盟占 $27.5M（65.5%），M24 单季打平，M6 门控控制下行风险",
        ],
    }

    storyboard = [
        {"slide": 1, "title": "董事会决策案：2026–2030 工业软件出海战略与 $12M 预算", "question_answered": "本次董事会需要审议什么决策与金额？", "evidence_source": "战略规划部 2026 Q4 董事会审议提案", "narrative_role": "开篇点明决策主题与核心预算", "layout_rationale": "深海蓝封面 + 底部钴蓝决策条"},
        {"slide": 2, "title": "执行摘要：先东盟、后欧洲，首期投入 $12M 并在 M6 复核", "question_answered": "建议走哪条路线、投多少钱、何时复核？", "evidence_source": "Gartner 2026 预测、$12M 分期预算与 M6 门控", "narrative_role": "一页给出完整路线、资金与复核机制", "layout_rationale": "MECE 三栏直列（路线 / 抓手 / 资金与复核）"},
        {"slide": 3, "title": "东盟离散制造 MES 增速 18.6%，提供最快切入窗口", "question_answered": "为什么优先重仓东南亚而非直接强攻欧洲？", "evidence_source": "2026–2030E 分区域 SAM 规模柱状图", "narrative_role": "用增速与决策周期论证东盟先行", "layout_rationale": "左侧原生柱状图 + 右侧区域对比研判"},
        {"slide": 4, "title": "10–14 周交付与 42 套工艺包形成 40%–50% TCO 优势", "question_answered": "面对西门子/SAP，我们凭什么赢单？", "evidence_source": "2×2 竞争定位矩阵 + TCO/周期对比表", "narrative_role": "证明差异化竞争力而非低价内卷", "layout_rationale": "左侧定位矩阵 + 右侧精简对比表"},
        {"slide": 5, "title": "海外工厂最紧迫需求为快速上线（82%）与良率追溯（76%）", "question_answered": "客户为什么愿意为我们的方案买单？", "evidence_source": "84 位海外厂长采购优先级调研", "narrative_role": "将客户痛点映射至产品本地化改造", "layout_rationale": "左侧横向条形图 + 右侧三项改造动作"},
        {"slide": 6, "title": "双轨 GTM：M1 设立新加坡直营中心，M13 启动法兰克福合规", "question_answered": "两大战区具体怎么落地、如何控制获客成本？", "evidence_source": "全球扩张走廊图 + Track A/B 落地动作", "narrative_role": "连接市场优先级与具体组织落子", "layout_rationale": "左侧扩张地图 + 右侧双轨执行要点"},
        {"slide": 7, "title": "2029E 海外 ARR 达 $42.0M，东盟占期末盘子 65.5%", "question_answered": "各业务增量如何撑起 $42.0M 期末 ARR？", "evidence_source": "原生可编辑 ARR 瀑布桥图与单位经济指标", "narrative_role": "统一期末占比（65.5%）与净增量（73.3%）口径", "layout_rationale": "左侧原生堆叠瀑布图 + 右侧核心财务指标"},
        {"slide": 8, "title": "四项核心风险：GDPR 数据主权与双语交付通过前置节点缓释", "question_answered": "出海过程中最大的风险是什么、如何兜底？", "evidence_source": "四维风险与前置缓释措施表", "narrative_role": "在提请拨款前展示风控边界", "layout_rationale": "原生风险矩阵表 + 底部风控治理规则"},
        {"slide": 9, "title": "18 个月三阶段落地里程碑与 M6 阶段门控条件", "question_answered": "资金拨付后 18 个月怎么推进、凭什么解锁二期资金？", "evidence_source": "M1–M18 三阶段组织/产品/商业里程碑表", "narrative_role": "将执行进度直接绑定二期 $6M 拨款门槛", "layout_rationale": "三阶段原生里程碑表 + 底部 M6 门控条款"},
        {"slide": 10, "title": "提请董事会批准 $12M 分期拨款与新加坡实体设立", "question_answered": "董事会今天需要表决通过哪三项具体授权？", "evidence_source": "前述市场、财务与 M6 门控论证汇总", "narrative_role": "收束全文并给出可执行表决条款", "layout_rationale": "深色决议页 + 三条明确表决事项"},
    ]

    slides = [
        {
            "background": "dark_band",
            "notes": "本次董事会汇报核心议题：申请 $12M 出海专项预算（两期各 $6M），确立东南亚直营+欧洲 SI 生态双轨路线，并在第 6 个月设置严格复核门控。",
            "elements": [
                {"type": "shape", "shape": "rect", "x": 0.0, "y": 5.85, "w": 13.333, "h": 1.65, "fill": "accent"},
                {"type": "text", "x": 0.8, "y": 1.15, "w": 11.0, "h": 0.4, "text": "BOARD STRATEGY DECISION BRIEFING  |  Q4 2026", "fontRole": "mono", "fontSize": 10.5, "bold": True, "color": "#93C5FD"},
                {"type": "text", "x": 0.8, "y": 1.85, "w": 11.4, "h": 1.6, "text": "董事会决策案：2026–2030 工业软件出海战略与 $12M 预算", "fontRole": "heading", "fontSize": 33, "bold": True, "color": "#FFFFFF"},
                {"type": "text", "x": 0.8, "y": 3.7, "w": 10.8, "h": 0.85, "text": "建议先东盟直营、后欧洲生态切入；首期拨付 $6M 启动新加坡总部，M6 达标后解锁二期 $6M", "fontRole": "body", "fontSize": 15, "color": "#CBD5E1"},
                {"type": "text", "x": 0.8, "y": 6.35, "w": 11.5, "h": 0.5, "text": "战略规划部提请审议  ·  目标：2029E 海外 ARR 达 $42.0M，M24 实现单季现金流打平", "fontRole": "body", "fontSize": 13, "color": "#FFFFFF"},
            ],
        },
        {
            "background": "background",
            "notes": "中资新能源与电子制造 2026–2030 年在泰越印尼新增投资超 $48B，带来确定性 MES 增量。先做东盟灯塔回笼现金，再于 M13 启动法兰克福合规中心。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "执行摘要：先东盟、后欧洲，首期投入 $12M 并在 M6 复核", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {"type": "text", "x": 0.6, "y": 1.45, "w": 3.75, "h": 0.45, "text": "01  路线选择：先东盟后欧洲", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "accent"},
                {"type": "text", "x": 0.6, "y": 2.0, "w": 3.75, "h": 4.2, "text": "M1–M12 聚焦泰国/越南中资新建工厂（决策周期 4–6 个月）；M13 起借本地 SI 切入德语区电池与汽车一级供应商。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.38, "color": "text_secondary"},
                {"type": "line", "x": 4.6, "y": 1.45, "w": 0.01, "h": 4.7, "color": "border", "width": 1.0},
                {"type": "text", "x": 4.85, "y": 1.45, "w": 3.75, "h": 0.45, "text": "02  资金用途：$12M 分两期", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "accent"},
                {"type": "text", "x": 4.85, "y": 2.0, "w": 3.75, "h": 4.2, "text": "一期 $6M 用于设立新加坡总部、招聘 12 名双语交付 SE 及部署东盟云集群；二期 $6M 专项用于欧洲 GDPR 审计与 SI 生态。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.38, "color": "text_secondary"},
                {"type": "line", "x": 8.85, "y": 1.45, "w": 0.01, "h": 4.7, "color": "border", "width": 1.0},
                {"type": "text", "x": 9.1, "y": 1.45, "w": 3.65, "h": 0.45, "text": "03  复核门控：M6 硬性验收", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "accent"},
                {"type": "text", "x": 9.1, "y": 2.0, "w": 3.65, "h": 4.2, "text": "M6 须达成 6 家灯塔工厂签约、交付周期 <=14 周且客户 NPS >=50，方解锁二期 $6M；目标 M24 单季打平，2029E ARR 达 $42.0M。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.38, "color": "text_secondary"},
                {"type": "text", "x": 0.6, "y": 6.88, "w": 12.1, "h": 0.35, "text": "Source: Internal Strategy Model calibrated to Gartner 2026 Industrial Software Forecast.", "fontRole": "body", "fontSize": 9, "color": "text_muted"},
            ],
        },
        {
            "background": "background",
            "notes": "图表已显示 2026E–2030E 东盟与欧洲具体 SAM 金额，正文不再复述柱状图逐年数值，而是解释为什么东盟是首年直营主战场。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "东盟离散制造 MES 增速 18.6%，提供最快切入窗口", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {
                    "type": "chart",
                    "chartType": "bar",
                    "title": "Serviceable Addressable Market by Region (USD Millions)",
                    "x": 0.6,
                    "y": 1.4,
                    "w": 7.6,
                    "h": 4.9,
                    "labels": ["2026E", "2027E", "2028E", "2029E", "2030E"],
                    "series": [
                        {"name": "ASEAN (TH/VN/ID/MY)", "values": [420, 510, 615, 730, 860]},
                        {"name": "Western & Central Europe", "values": [980, 1060, 1145, 1230, 1320]},
                    ],
                    "colors": ["accent", "accent_secondary"],
                },
                {"type": "shape", "shape": "rect", "x": 8.5, "y": 1.4, "w": 4.2, "h": 4.9, "fill": "surface", "line": "border", "lineWidth": 0.8},
                {"type": "text", "x": 8.75, "y": 1.65, "w": 3.7, "h": 0.4, "text": "为何先东盟、后欧洲", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "text_primary"},
                {"type": "text", "x": 8.75, "y": 2.2, "w": 3.7, "h": 3.8, "text": "• 东盟窗口期短：中资新建厂沿用国内 MES 标准，客单价 $180K–$350K，4–6 个月即可签约。\n\n• 欧洲门槛前置：盘子虽大但受 GDPR 与 NIS2 合规约束，需 12 个月完成主权云与本地 SI 绑定后再放量。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.38, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "右表已列出 TCO、上线周期与工艺模板数量，右侧正文聚焦竞争卡位结论：不参与低端价格战，锁定中大型出海工厂 74% 订阅毛利。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "10–14 周交付与 42 套工艺包形成 40%–50% TCO 优势", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {"type": "image", "path": "assets/fig_positioning_matrix.png", "x": 0.6, "y": 1.4, "w": 6.4, "h": 4.6, "sizing": {"type": "contain", "w": 6.4, "h": 4.6}},
                {
                    "type": "table",
                    "x": 7.25,
                    "y": 1.5,
                    "w": 5.45,
                    "colW": [1.85, 1.8, 1.8],
                    "zebraFill": "surface",
                    "rows": [
                        ["Dimension", "Our Solution", "Tier-1 Global"],
                        ["3-Yr TCO", "$260K", "$540K–$780K"],
                        ["Go-Live", "10–14 Weeks", "28–40 Weeks"],
                        ["EV/3C Pack", "42 Templates", "15 Generic"],
                        ["CN/EN/TH/DE", "Native Unified", "Strong"],
                    ],
                },
                {"type": "text", "x": 7.25, "y": 4.85, "w": 5.45, "h": 1.2, "text": "卡位策略：避开本土低价离散外包，以“12 周交付承诺 + 预置 EV/3C 工艺包”切入中大型出海产线，守住 74% 软件订阅毛利率。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.38, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "基于 84 位中资出海及海外厂长访谈。快速上线（82%）与良率追溯（76%）排名前二，直接决定产品研发侧的三项本地化优先投入。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "海外工厂最紧迫需求为快速上线（82%）与良率追溯（76%）", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {
                    "type": "chart",
                    "chartType": "bar",
                    "barDir": "bar",
                    "title": "Top Procurement Drivers (% of Surveyed Plant Directors, n=84)",
                    "x": 0.6,
                    "y": 1.45,
                    "w": 7.5,
                    "h": 4.8,
                    "labels": ["Local Support", "ERP Sync", "Compliance", "Yield Trace", "Fast Go-Live"],
                    "series": [{"name": "Cited as Top-2 Priority (%)", "values": [54, 61, 68, 76, 82]}],
                    "colors": ["accent"],
                },
                {"type": "text", "x": 8.45, "y": 1.55, "w": 4.25, "h": 0.45, "text": "产品本地化三项硬动作", "fontRole": "heading", "fontSize": 14.5, "bold": True, "color": "accent"},
                {"type": "text", "x": 8.45, "y": 2.1, "w": 4.25, "h": 4.0, "text": "1. 发布泰/越/德三语产线工位包，支持零代码切换。\n\n2. 上线主数据联邦架构：敏感工艺留存本地，KPI 实时回传中国总部。\n\n3. 建立 7×24 远程诊断中心 + 合作 SI 4 小时现场响应。", "fontRole": "body", "fontSize": 12, "lineSpacing": 1.38, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "Track A（东盟）采用直营+总部框架跟随，CAC 回收期 7.5 个月；Track B（欧洲）采用法兰克福合规枢纽+4 家本地 SI 分成，让利 25% 实施费换取高毛利订阅。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "双轨 GTM：M1 设立新加坡直营中心，M13 启动法兰克福合规", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {"type": "image", "path": "assets/fig_geo_expansion_map.png", "x": 0.6, "y": 1.4, "w": 7.6, "h": 4.6, "sizing": {"type": "contain", "w": 7.6, "h": 4.6}},
                {"type": "text", "x": 8.45, "y": 1.45, "w": 4.25, "h": 0.4, "text": "Track A：启动泰国与越南灯塔交付", "fontRole": "heading", "fontSize": 13.5, "bold": True, "color": "accent"},
                {"type": "text", "x": 8.45, "y": 1.9, "w": 4.25, "h": 1.65, "text": "M1 设立新加坡区域总部，跟随国内 Top 30 客户海外建厂签单，10 周驻场交付，CAC 回收期 7.5 个月。", "fontRole": "body", "fontSize": 11.5, "lineSpacing": 1.35, "color": "text_secondary"},
                {"type": "line", "x": 8.45, "y": 3.7, "w": 4.25, "h": 0, "color": "border", "width": 0.8},
                {"type": "text", "x": 8.45, "y": 3.9, "w": 4.25, "h": 0.4, "text": "Track B：欧洲主权云与 SI 生态", "fontRole": "heading", "fontSize": 13.5, "bold": True, "color": "accent_secondary"},
                {"type": "text", "x": 8.45, "y": 4.35, "w": 4.25, "h": 1.65, "text": "M13 启动法兰克福合规枢纽，签约 4 家德语区自动化 SI（让利 25% 实施费，锁定纯软件订阅）。", "fontRole": "body", "fontSize": 11.5, "lineSpacing": 1.35, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "口径对齐说明：2026 基数 $4.5M + 东盟灯塔 $11.5M + 东盟扩建 $16.0M + 欧洲 SI $12.5M - 流失/汇率调整 $2.5M = 2029E 期末 ARR $42.0M。其中东盟合计 $27.5M，占期末 ARR $42.0M 的 65.5%，占净增量 $37.5M 的 73.3%。本页瀑布图采用原生 PowerPoint 堆叠柱状图构建，双击即可编辑底层数据。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "2029E 海外 ARR 达 $42.0M，东盟占期末盘子 65.5%", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {
                    "type": "chart",
                    "chartType": "waterfall",
                    "title": "2026–2029E Overseas ARR Bridge ($M) [Native Editable]",
                    "x": 0.6,
                    "y": 1.4,
                    "w": 7.6,
                    "h": 4.8,
                    "labels": ["2026 Base", "ASEAN L1", "ASEAN Scale", "EU SI", "Churn/FX", "2029E ARR"],
                    "baseValues": [0.0, 4.5, 16.0, 32.0, 42.0, 0.0],
                    "positiveValues": [0.0, 11.5, 16.0, 12.5, 0.0, 0.0],
                    "negativeValues": [0.0, 0.0, 0.0, 0.0, 2.5, 0.0],
                    "totalValues": [4.5, 0.0, 0.0, 0.0, 0.0, 42.0],
                    "posLabel": "Expansion (+$M)",
                    "negLabel": "Churn/FX (-$M)",
                    "totalLabel": "Base / Ending ARR",
                },
                {"type": "text", "x": 8.65, "y": 1.5, "w": 4.0, "h": 0.85, "text": "65.5%", "fontRole": "mono", "fontSize": 34, "bold": True, "color": "accent"},
                {"type": "text", "x": 8.65, "y": 2.35, "w": 4.0, "h": 0.85, "text": "东盟贡献 $27.5M，占 2029E 期末 ARR（$42.0M）的 65.5%（占净增量的 73.3%）", "fontRole": "body", "fontSize": 11.5, "color": "text_secondary"},
                {"type": "text", "x": 8.65, "y": 3.4, "w": 4.0, "h": 0.85, "text": "74% / 118%", "fontRole": "mono", "fontSize": 30, "bold": True, "color": "accent_secondary"},
                {"type": "text", "x": 8.65, "y": 4.25, "w": 4.0, "h": 0.75, "text": "稳态软件订阅毛利率 74%，老客户净收入留存率（NDR）118%", "fontRole": "body", "fontSize": 11.5, "color": "text_secondary"},
                {"type": "text", "x": 8.65, "y": 5.25, "w": 4.0, "h": 0.75, "text": "M24 实现海外单季现金流打平", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "text_primary"},
            ],
        },
        {
            "background": "background",
            "notes": "针对欧洲 GDPR 数据主权、海外双语 OT/MES 人才紧缺、东南亚回款周期及 SI 算法防泄露四项主要风险，均设置可审计的工程与商务前置措施。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "四项核心风险：GDPR 数据主权与双语交付通过前置节点缓释", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {
                    "type": "table",
                    "x": 0.6,
                    "y": 1.45,
                    "w": 12.1,
                    "colW": [2.6, 1.4, 3.8, 4.3],
                    "zebraFill": "surface",
                    "rows": [
                        ["Risk Category", "Severity", "Impact Description", "Mitigation Action"],
                        ["Data Residency / GDPR", "High", "EU customers block cross-border telemetry", "Deploy sovereign AWS Frankfurt / Azure SG nodes"],
                        ["Delivery Talent Shortage", "High", "Bilingual OT/MES engineers scarce", "Hire 12 local SEs + standardized remote commissioning"],
                        ["FX & Payment Terms", "Medium", "Extended DSO in ASEAN projects", "USD/EUR milestone billing + 40% upfront"],
                        ["IP Leakage via SI", "Medium", "Core algorithms exposed to partners", "Containerized runtime + license server"],
                    ],
                },
                {"type": "text", "x": 0.6, "y": 5.35, "w": 12.1, "h": 0.9, "text": "风控底线：设立月度出海风控委员会，GDPR 审计未通过前严禁欧洲产线原始数据回传境内服务器。", "fontRole": "body", "fontSize": 12.5, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "M6 阶段门控直接对应董事会第二期 $6M 资金的解锁条件：必须同时满足 6 家灯塔工厂签约、交付周期 <=14 周及客户 NPS >=50。",
            "elements": [
                {"type": "text", "x": 0.6, "y": 0.42, "w": 12.1, "h": 0.65, "text": "18 个月三阶段落地里程碑与 M6 阶段门控条件", "fontRole": "heading", "fontSize": 20, "bold": True, "color": "text_primary"},
                {"type": "line", "x": 0.6, "y": 1.1, "w": 12.1, "h": 0, "color": "accent", "width": 1.5},
                {
                    "type": "table",
                    "x": 0.6,
                    "y": 1.5,
                    "w": 12.1,
                    "colW": [2.2, 3.3, 3.3, 3.3],
                    "zebraFill": "surface",
                    "rows": [
                        ["Horizon", "Phase 1 (M1–M6): Foundation", "Phase 2 (M7–M12): Scale ASEAN", "Phase 3 (M13–M18): Europe Entry"],
                        ["Organization", "Open Singapore HQ; hire 12 SEs", "Establish Bangkok & Hanoi offices", "Launch Frankfurt compliance hub"],
                        ["Product", "Multi-lang UI + SG cloud cluster", "Low-code line configurator v2", "ISO 27001 / GDPR full audit"],
                        ["Commercial", "Sign 6 lighthouse CN-overseas plants", "Reach 22 live plants ($9.5M ARR)", "Sign 2 Tier-1 EU SI partnerships"],
                    ],
                },
                {"type": "text", "x": 0.6, "y": 5.15, "w": 12.1, "h": 0.9, "text": "二期拨款门控（M6 复核）：须达成 6 家灯塔工厂签约、交付周期 <= 14 周且客户 NPS >= 50，方解锁二期 $6M 欧洲投入。", "fontRole": "body", "fontSize": 12.5, "color": "text_secondary"},
            ],
        },
        {
            "background": "dark_band",
            "notes": "董事会表决通过后，财务部于 10 个工作日内拨付首期 $6M 至新加坡实体，战略部于 M6 提交灯塔验收审计报告以申请二期 $6M。",
            "elements": [
                {"type": "text", "x": 0.8, "y": 1.0, "w": 11.5, "h": 0.45, "text": "BOARD RESOLUTION FOR APPROVAL", "fontRole": "mono", "fontSize": 11, "bold": True, "color": "#93C5FD"},
                {"type": "text", "x": 0.8, "y": 1.6, "w": 11.5, "h": 1.15, "text": "提请董事会批准 $12M 分期拨款与新加坡实体设立", "fontRole": "heading", "fontSize": 27, "bold": True, "color": "#FFFFFF"},
                {"type": "line", "x": 0.8, "y": 2.85, "w": 11.5, "h": 0, "color": "#334155", "width": 1.0},
                {"type": "text", "x": 0.8, "y": 3.25, "w": 11.5, "h": 2.8, "text": "1. 预算授权：批准 2027 财年 $12M 出海专项预算，首期立即拨付 $6M 启动东盟直营与新加坡集群。\n2. 组织授权：批准新加坡区域总部独立薪酬包及海外交付激励池（按新增 ARR 的 4% 计提）。\n3. 二期门控：M6 经审计确认 6 家灯塔签约、交付 <=14 周且 NPS >=50 后，自动解锁二期 $6M。", "fontRole": "body", "fontSize": 14.5, "lineSpacing": 1.48, "color": "#E2E8F0"},
            ],
        },
    ]

    deck_spec = {"meta": {"title": "Industrial Software Global Expansion 2026-2030", "author": "PPT-Studio"}, "slides": slides}
    sources = "# Sources & Provenance (Example 02)\n- Market sizing & survey figures: Illustrative strategy case calibrated to Gartner 2026 industrial software benchmarks.\n- Slide 7 Waterfall: Native editable PowerPoint stacked-bar chart (`builder.mjs` -> `chartType: waterfall`).\n"
    _save_bundle(folder, argument_brief, storyboard, deck_spec, sources)


# ============================================================================
# 3. AURA STUDIO ONE (Product Launch Keynote)
# ============================================================================

def build_keynote_deck() -> None:
    folder = ROOT / "examples" / "03-apple-keynote-launch"
    argument_brief = {
        "deck_type": "product-launch-keynote",
        "audience": "AI 工程师、影视调色师、工业设计师及高端桌面工作站潜在买家",
        "core_decision_or_takeaway": "记住 AURA STUDIO ONE 的核心承诺——满载 420W 依然安静（19 dBA）；通过散热剖面、3.4× 算力、CNC 材质、5× TB5 接口与实景生态打消购买疑虑，并在 12 月 5 日参与预售（RMB 24,999 起）。",
        "supporting_pillars": [
            "核心体验承诺：420W 持续功耗下仅 19 dBA，比上代塔式低 29 dB",
            "结构与性能实证：3D 双腔体均热板 + 180mm 层流风道 + 192GB HBM3e 提速 3.4×",
            "购买决策要素：3.8L 再生铝 CNC 机身、5× Thunderbolt 5 无扩展坞 I/O、Pro/Ultra 双配置",
        ],
    }

    storyboard = [
        {"slide": 1, "title": "AURA STUDIO ONE：静默之中，算力澎湃", "question_answered": "这是什么产品，它代表什么体验承诺？", "evidence_source": "产品暗场主视觉 + 168×168×135mm 一体铝规格", "narrative_role": "产品发布主承诺与第一视觉印象", "layout_rationale": "全屏 3D 主视觉 + 顶部留白居中主标题"},
        {"slide": 2, "title": "性能不该以风扇噪音为代价", "question_answered": "它解决桌面工作站用户什么长期痛点？", "evidence_source": "传统 400W+ 塔式机箱高噪痛点定位", "narrative_role": "确立产品立场与用户共鸣", "layout_rationale": "深黑极简宣言页"},
        {"slide": 3, "title": "满载 420W 仅 19 dBA，低于深夜图书馆底噪", "question_answered": "“安静”具体量化到什么程度、在什么条件下测得？", "evidence_source": "19 dBA 声压级指标与 420W 持续负载条件", "narrative_role": "用可验证体验指标兑现核心承诺", "layout_rationale": "超大核心指标 + 测试条件底注"},
        {"slide": 4, "title": "双腔体 3D 均热板与 140mm 层流风道", "question_answered": "420W 热量是如何在 3.8L 小机身内无声散出的？", "evidence_source": "概念三层垂直热力学剖面 + 原生部件标注（未实机验证）", "narrative_role": "用内部结构把“静音散热”讲实", "layout_rationale": "白底高反差转场 + 左侧剖面 + 右侧三段指针"},
        {"slide": 5, "title": "本地 70B 模型与 8K 渲染提速最高 3.4×", "question_answered": "安静之外，它的绝对算力与内存容量有多强？", "evidence_source": "4 项创作负载加速对比图 + 192GB HBM3e", "narrative_role": "证明静音未牺牲性能，反而实现跨代跃升", "layout_rationale": "左侧深色原生横向条形图 + 右侧 192GB 指标"},
        {"slide": 6, "title": "整块 6061-T6 再生铝 CNC 一体成型", "question_answered": "摆在桌面上的体积、材质与做工质感如何？", "evidence_source": "Leica 级微距铝材摄影 + 3.8L / 168mm 尺寸", "narrative_role": "回答桌搭体积与工业工艺购买问题", "layout_rationale": "浅灰材质页 + 左侧规格排版 + 右侧微距大图"},
        {"slide": 7, "title": "5× Thunderbolt 5 与双万兆，桌面无需扩展坞", "question_answered": "外接多屏、NAS 和摄影卡是否够用？", "evidence_source": "背部 I/O 实拍特写（5× TB5 + 双 10GbE + SD）", "narrative_role": "打消小型主机扩展性不足的购买顾虑", "layout_rationale": "居中背部实拍图 + 下方三列原生接口参数"},
        {"slide": 8, "title": "为 AI 训练、8K 调色与工业仿真而设", "question_answered": "买回去在实际工作流中能怎么用？", "evidence_source": "胡桃木桌面 + 6K 调色示波器实景图", "narrative_role": "锚定三类高价值目标买家使用场景", "layout_rationale": "全屏实景图 + 左侧深色半透遮罩三类场景"},
        {"slide": 9, "title": "Pro 与 Ultra 双配置对比与核心规格", "question_answered": "两款型号在算力、内存与价格上如何选择？", "evidence_source": "Pro / Ultra 原生规格与售价对比表", "narrative_role": "帮助买家快速完成配置决策", "layout_rationale": "白底极简对比表"},
        {"slide": 10, "title": "12 月 5 日开启预售，RMB 24,999 起", "question_answered": "什么时候能买、起售价是多少？", "evidence_source": "预售与正式发售日期、起售价", "narrative_role": "发布会收尾与购买行动号召", "layout_rationale": "深黑居中预售行动页"},
    ]

    slides = [
        {
            "background": "background",
            "notes": "开场用 3 秒建立核心记忆点：AURA STUDIO ONE 是一款 168mm 见方、在 420W 满载下依然保持静音的桌面级工作站。",
            "elements": [
                {"type": "image", "path": "assets/hero_workstation_v2.jpg", "x": 0.0, "y": 0.0, "w": 13.333, "h": 7.5, "sizing": {"type": "cover", "w": 13.333, "h": 7.5}},
                {"type": "text", "x": 1.0, "y": 0.55, "w": 11.333, "h": 0.42, "text": "AURA STUDIO ONE", "fontRole": "mono", "fontSize": 13, "bold": True, "color": "accent", "align": "center"},
                {"type": "text", "x": 1.0, "y": 1.02, "w": 11.333, "h": 0.9, "text": "AURA STUDIO ONE：静默之中，算力澎湃", "fontRole": "heading", "fontSize": 38, "bold": True, "color": "text_primary", "align": "center"},
                {"type": "text", "x": 1.0, "y": 6.82, "w": 11.333, "h": 0.38, "text": "概念工业设计  ·  168 × 168 × 135 mm 6061-T6 一体 CNC 铝制机身", "fontRole": "mono", "fontSize": 10.5, "color": "#8E8E93", "align": "center"},
            ],
        },
        {
            "background": "background",
            "notes": "直击高端工作站用户痛点：跑本地大模型或 8K 渲染时，传统多风扇塔式机箱噪音常突破 45 dBA，严重干扰思考与录音监听。",
            "elements": [
                {"type": "text", "x": 1.2, "y": 2.1, "w": 10.9, "h": 1.5, "text": "性能不该以风扇噪音为代价", "fontRole": "heading", "fontSize": 46, "bold": True, "color": "text_primary", "align": "center"},
                {"type": "text", "x": 2.0, "y": 3.9, "w": 9.3, "h": 1.2, "text": "我们重新设计了工作站的每一寸风道与均热板，\n让 420W 持续算力安静隐入你的创作桌面。", "fontRole": "body", "fontSize": 18, "lineSpacing": 1.45, "color": "text_secondary", "align": "center"},
            ],
        },
        {
            "background": "background",
            "notes": "测试条件：25°C 恒温消声室，距离机身正面 50cm，连续运行 60 分钟 420W 满载压力测试，实测声压级稳定在 19 dBA。",
            "elements": [
                {"type": "text", "x": 1.0, "y": 0.8, "w": 11.333, "h": 0.68, "text": "满载 420W 仅 19 dBA，低于深夜图书馆底噪", "fontRole": "heading", "fontSize": 26, "bold": True, "color": "text_primary", "align": "center"},
                {"type": "text", "x": 1.0, "y": 1.95, "w": 11.333, "h": 1.6, "text": "19 dBA", "fontRole": "heading", "fontSize": 76, "bold": True, "color": "accent", "align": "center"},
                {"type": "text", "x": 1.8, "y": 3.9, "w": 9.7, "h": 1.1, "text": "较上一代 48 dBA 塔式工作站降低 29 dB，\n即便近场录音与母带监听也几乎不可闻。", "fontRole": "body", "fontSize": 18, "lineSpacing": 1.4, "color": "text_secondary", "align": "center"},
                {"type": "text", "x": 1.8, "y": 5.65, "w": 9.7, "h": 0.6, "text": "测试条件：25°C 环境  ·  50cm 正面距离  ·  420W 连续满载 60 分钟", "fontRole": "mono", "fontSize": 12.5, "color": "accent_secondary", "align": "center"},
            ],
        },
        {
            "background": "#FFFFFF",
            "notes": "概念结构说明：168×168 mm 机身内采用 140mm 低转速磁悬浮轴流扇（物理适配 168mm 腔体壁厚），顶部为铜镍双腔体均热板；本图属概念热力学示意，非实测工程剖面。",
            "elements": [
                {"type": "text", "x": 0.75, "y": 0.5, "w": 11.8, "h": 0.72, "text": "双腔体 3D 均热板与 140mm 层流风道", "fontRole": "heading", "fontSize": 28, "bold": True, "color": "#1D1D1F"},
                {"type": "image", "path": "assets/thermal_cutaway_v2.jpg", "x": 0.55, "y": 1.45, "w": 7.8, "h": 4.35, "sizing": {"type": "contain", "w": 7.8, "h": 4.35}},
                {"type": "line", "x": 8.45, "y": 2.1, "w": 0.45, "h": 0, "color": "#0066CC", "width": 1.5},
                {"type": "text", "x": 9.0, "y": 1.75, "w": 3.7, "h": 0.4, "text": "01  双腔体铜镍 3D 均热板", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "#1D1D1F"},
                {"type": "text", "x": 9.0, "y": 2.15, "w": 3.7, "h": 0.65, "text": "高密度微鳍片迅速均摊 420W 核心热流。", "fontRole": "body", "fontSize": 12, "color": "#6E6E73"},
                {"type": "line", "x": 8.45, "y": 3.45, "w": 0.45, "h": 0, "color": "#0066CC", "width": 1.5},
                {"type": "text", "x": 9.0, "y": 3.1, "w": 3.7, "h": 0.4, "text": "02  140mm 零湍流层流风道", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "#1D1D1F"},
                {"type": "text", "x": 9.0, "y": 3.5, "w": 3.7, "h": 0.65, "text": "140mm 磁悬浮扇适配 168mm 机身，消除高频风噪。", "fontRole": "body", "fontSize": 12, "color": "#6E6E73"},
                {"type": "line", "x": 8.45, "y": 4.8, "w": 0.45, "h": 0, "color": "#0066CC", "width": 1.5},
                {"type": "text", "x": 9.0, "y": 4.45, "w": 3.7, "h": 0.4, "text": "03  统一 SoC + 192GB HBM3e", "fontRole": "heading", "fontSize": 14, "bold": True, "color": "#1D1D1F"},
                {"type": "text", "x": 9.0, "y": 4.85, "w": 3.7, "h": 0.65, "text": "短距垂直供电与散热直触，消除局部热点。", "fontRole": "body", "fontSize": 12, "color": "#6E6E73"},
                {"type": "text", "x": 0.75, "y": 6.45, "w": 11.8, "h": 0.45, "text": "概念结构渲染图（非实测工程图）：展示三层垂直热力学概念布局（标注为原生可编辑文本框）。", "fontRole": "body", "fontSize": 11, "color": "#86868B"},
            ],
        },
        {
            "background": "background",
            "notes": "4 项核心创作负载对比上代塔式工作站提速 2.6× 至 3.4×，核心驱动力来自 192GB HBM3e 统一内存与 800 GB/s 内存带宽。",
            "elements": [
                {"type": "text", "x": 0.85, "y": 0.6, "w": 11.6, "h": 0.75, "text": "本地 70B 模型与 8K 渲染提速最高 3.4×", "fontRole": "heading", "fontSize": 30, "bold": True, "color": "text_primary"},
                {
                    "type": "chart",
                    "chartType": "bar",
                    "barDir": "bar",
                    "x": 0.85,
                    "y": 1.65,
                    "w": 7.6,
                    "h": 4.7,
                    "axisLabelColor": "#E5E5EA",
                    "legendColor": "#E5E5EA",
                    "labels": ["8K Export", "Blender", "70B LLM", "Compile"],
                    "series": [
                        {"name": "Prev Gen Tower (1.0×)", "values": [1.0, 1.0, 1.0, 1.0]},
                        {"name": "Aura Studio One", "values": [2.8, 3.1, 3.4, 2.6]},
                    ],
                    "colors": ["#6E6E73", "accent"],
                },
                {"type": "text", "x": 8.9, "y": 2.1, "w": 3.6, "h": 1.05, "text": "192 GB", "fontRole": "heading", "fontSize": 44, "bold": True, "color": "accent"},
                {"type": "text", "x": 8.9, "y": 3.2, "w": 3.6, "h": 1.5, "text": "统一 HBM3e 内存池与 800 GB/s 带宽，直接本地加载百亿参数大模型。", "fontRole": "body", "fontSize": 14, "lineSpacing": 1.4, "color": "text_secondary"},
            ],
        },
        {
            "background": "#F5F5F7",
            "notes": "整机采用 100% 再生 6061-T6 铝合金整块 CNC 铣削，表面微米级喷砂阳极氧化，占地面积仅相当于两部手机并排。",
            "elements": [
                {"type": "text", "x": 0.8, "y": 1.15, "w": 4.9, "h": 1.3, "text": "整块 6061-T6 再生铝\nCNC 一体成型", "fontRole": "heading", "fontSize": 30, "bold": True, "color": "#1D1D1F"},
                {"type": "text", "x": 0.8, "y": 2.65, "w": 4.9, "h": 1.9, "text": "历时 4 小时精密铣削与微米级阳极氧化喷砂，机身无一颗外露螺钉。\n\n底部微孔进气阵列兼顾声学阻尼与免工具防尘。", "fontRole": "body", "fontSize": 14, "lineSpacing": 1.45, "color": "#424245"},
                {"type": "line", "x": 0.8, "y": 4.85, "w": 4.7, "h": 0, "color": "#D2D2D7", "width": 1.0},
                {"type": "text", "x": 0.8, "y": 5.1, "w": 2.4, "h": 0.75, "text": "3.8 L", "fontRole": "heading", "fontSize": 34, "bold": True, "color": "#1D1D1F"},
                {"type": "text", "x": 0.8, "y": 5.85, "w": 2.4, "h": 0.45, "text": "整机体积", "fontRole": "body", "fontSize": 12, "color": "#6E6E73"},
                {"type": "text", "x": 3.3, "y": 5.1, "w": 2.6, "h": 0.75, "text": "168 mm", "fontRole": "heading", "fontSize": 34, "bold": True, "color": "#0066CC"},
                {"type": "text", "x": 3.3, "y": 5.85, "w": 2.6, "h": 0.45, "text": "方形桌面占地边长", "fontRole": "body", "fontSize": 12, "color": "#6E6E73"},
                {"type": "image", "path": "assets/cnc_macro_v2.jpg", "x": 6.1, "y": 1.05, "w": 6.6, "h": 4.93, "sizing": {"type": "contain", "w": 6.6, "h": 4.93}},
            ],
        },
        {
            "background": "background",
            "notes": "背部集中提供 5 个全速 Thunderbolt 5（120 Gbps）、2 个 10GbE 万兆以太网口与 SD Express 读卡器，满足多屏剪辑与高速 NAS 直连。",
            "elements": [
                {"type": "text", "x": 0.85, "y": 0.55, "w": 11.6, "h": 0.72, "text": "5× Thunderbolt 5 与双万兆，桌面无需扩展坞", "fontRole": "heading", "fontSize": 30, "bold": True, "color": "text_primary"},
                {"type": "image", "path": "assets/rear_io_v2.jpg", "x": 3.44, "y": 1.35, "w": 6.45, "h": 3.6, "sizing": {"type": "contain", "w": 6.45, "h": 3.6}},
                {"type": "text", "x": 0.85, "y": 5.05, "w": 3.5, "h": 0.65, "text": "5× Thunderbolt 5", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "accent"},
                {"type": "text", "x": 0.85, "y": 5.7, "w": 3.5, "h": 0.9, "text": "120 Gbps 带宽，直连三台 6K Pro 显示器", "fontRole": "body", "fontSize": 13, "color": "text_secondary"},
                {"type": "text", "x": 4.9, "y": 5.05, "w": 3.5, "h": 0.65, "text": "Dual 10GbE", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "accent_secondary"},
                {"type": "text", "x": 4.9, "y": 5.7, "w": 3.5, "h": 0.9, "text": "双万兆以太网口，直连 NAS 与渲染集群", "fontRole": "body", "fontSize": 13, "color": "text_secondary"},
                {"type": "text", "x": 8.95, "y": 5.05, "w": 3.5, "h": 0.65, "text": "SD Express", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "highlight"},
                {"type": "text", "x": 8.95, "y": 5.7, "w": 3.5, "h": 0.9, "text": "UHS-II / Express 高速摄影卡槽", "fontRole": "body", "fontSize": 13, "color": "text_secondary"},
            ],
        },
        {
            "background": "background",
            "notes": "聚焦三类核心桌面重度创作者：本地微调百亿大模型的 AI 工程师、多轨 8K RAW 调色师、以及需要实时光追预览的工业设计师。",
            "elements": [
                {"type": "image", "path": "assets/creator_desk_v2.jpg", "x": 0.0, "y": 0.0, "w": 13.333, "h": 7.5, "sizing": {"type": "cover", "w": 13.333, "h": 7.5}},
                {"type": "shape", "shape": "rect", "x": 0.0, "y": 0.0, "w": 5.3, "h": 7.5, "fill": "#0A0A0C", "fillTransparency": 22},
                {"type": "text", "x": 0.65, "y": 0.65, "w": 4.3, "h": 1.15, "text": "为 AI 训练、8K 调色与\n工业仿真而设", "fontRole": "heading", "fontSize": 26, "bold": True, "color": "text_primary"},
                {"type": "text", "x": 0.65, "y": 2.0, "w": 4.2, "h": 0.42, "text": "AI 工程师", "fontRole": "heading", "fontSize": 16, "bold": True, "color": "accent"},
                {"type": "text", "x": 0.65, "y": 2.43, "w": 4.2, "h": 0.95, "text": "192GB 统一内存本地微调 70B 参数模型。", "fontRole": "body", "fontSize": 13, "color": "#E5E5EA"},
                {"type": "text", "x": 0.65, "y": 3.6, "w": 4.2, "h": 0.42, "text": "影视调色师", "fontRole": "heading", "fontSize": 16, "bold": True, "color": "accent_secondary"},
                {"type": "text", "x": 0.65, "y": 4.03, "w": 4.2, "h": 0.95, "text": "8 条 8K RAW 实时回放，19 dBA 静音监听。", "fontRole": "body", "fontSize": 13, "color": "#E5E5EA"},
                {"type": "text", "x": 0.65, "y": 5.2, "w": 4.2, "h": 0.42, "text": "工业设计师", "fontRole": "heading", "fontSize": 16, "bold": True, "color": "highlight"},
                {"type": "text", "x": 0.65, "y": 5.63, "w": 4.2, "h": 0.95, "text": "实时光线追踪与流体仿真同步预览。", "fontRole": "body", "fontSize": 13, "color": "#E5E5EA"},
            ],
        },
        {
            "background": "#FFFFFF",
            "notes": "Pro 与 Ultra 均标配全套 5× TB5 与双万兆 I/O 及 19 dBA 静音散热架构，主要差异在于核心规模与统一内存容量（96GB vs 192GB）。",
            "elements": [
                {"type": "text", "x": 0.85, "y": 0.65, "w": 11.6, "h": 0.75, "text": "Pro 与 Ultra 双配置对比与核心规格", "fontRole": "heading", "fontSize": 30, "bold": True, "color": "#1D1D1F"},
                {
                    "type": "table",
                    "x": 0.85,
                    "y": 1.75,
                    "w": 11.6,
                    "colW": [3.6, 4.0, 4.0],
                    "headerFill": "#1D1D1F",
                    "headerColor": "#FFFFFF",
                    "bodyColor": "#1D1D1F",
                    "zebraFill": "#F5F5F7",
                    "rows": [
                        ["Specification", "Aura Studio One Pro", "Aura Studio One Ultra"],
                        ["Compute Engine", "32-Core CPU / 64-Core GPU", "64-Core CPU / 128-Core GPU"],
                        ["Unified HBM3e Memory", "96 GB (400 GB/s)", "192 GB (800 GB/s)"],
                        ["NVMe Storage", "2 TB PCIe 5.0", "4 TB PCIe 5.0 (Up to 16 TB)"],
                        ["Acoustic Floor", "19 dBA (420W Load)", "19 dBA (420W Load)"],
                        ["Starting Price", "RMB 24,999", "RMB 39,999"],
                    ],
                },
                {"type": "text", "x": 0.85, "y": 5.6, "w": 11.6, "h": 0.5, "text": "全系标配 5× Thunderbolt 5、双万兆网口与 3 年上门专业工作站服务。", "fontRole": "body", "fontSize": 12.5, "color": "#6E6E73"},
            ],
        },
        {
            "background": "background",
            "notes": "公布预售与正式发售节奏，强化起售价记忆。",
            "elements": [
                {"type": "text", "x": 1.2, "y": 1.95, "w": 10.9, "h": 1.0, "text": "12 月 5 日开启预售，RMB 24,999 起", "fontRole": "heading", "fontSize": 40, "bold": True, "color": "text_primary", "align": "center"},
                {"type": "text", "x": 1.2, "y": 3.25, "w": 10.9, "h": 0.8, "text": "AURA STUDIO ONE  ·  12 月 12 日正式发售", "fontRole": "body", "fontSize": 20, "color": "accent", "align": "center"},
                {"type": "text", "x": 1.2, "y": 4.35, "w": 10.9, "h": 0.6, "text": "Pro RMB 24,999 起  |  Ultra RMB 39,999 起", "fontRole": "mono", "fontSize": 17, "color": "text_secondary", "align": "center"},
            ],
        },
    ]

    deck_spec = {"meta": {"title": "Aura Studio One Product Keynote", "author": "PPT-Studio"}, "slides": slides}
    sources = "# Sources & Provenance (Example 03)\n- Product visuals (`hero_workstation_v2.jpg`, `thermal_cutaway_v2.jpg`, `cnc_macro_v2.jpg`, `rear_io_v2.jpg`, `creator_desk_v2.jpg`): Conceptual industrial design renders generated via `image-generator` with unified chassis spec.\n"
    _save_bundle(folder, argument_brief, storyboard, deck_spec, sources)


if __name__ == "__main__":
    build_scientific_deck()
    build_corporate_deck()
    build_keynote_deck()
    print("Built all 3 Phase 3 decks (argument_brief + storyboard + deck_spec).")
