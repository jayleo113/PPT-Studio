---
name: ppt-studio
description: Script-first, first-principles native PowerPoint production toolkit. Guides the agent from narrative argumentation & speakable copy validation to free-form visual composition (with style-matched TOC & section transitions, SVG->DrawingML, native charts/tables, speaker notes + .docx/.md script export) and real PowerPoint COM visual inspection.
---

# PPT-Studio 思考与制作指南

## 核心工作流：先成稿立论，后视觉排版（Script-First, Slide-Second）

**铁律：未通过文本阶段（`narrative_plan.json` + 预审），严禁开始画任何一页 SVG。**

1. **Step 1 · 先写全篇论证与口播总稿（`narrative_plan.json`）**：
   - **先读反 AI 文案规范**：动手写稿前必须完整读取 `skills/ppt-studio/anti_ai_copywriting.md`，封杀翻案腔（`不是…而是…` / `不仅…更…`）、机械承接词重复和段尾拔高。
   - **定演示模式**：默认采用 **Mode B · 展示读稿型**（适合课堂汇报、时政分享、课题答辩、跨人代讲）。屏上文字必须**逻辑自洽、可直接顺口念出**，禁用无主语碎片词条（如 `毫秒级匹配 · 全覆盖`）和未解释的英文缩写。
   - **定立论型目录与因果过渡（≥5 页默认标配）**：
     - 目录页必须直接亮出 3–4 步**“前提 → 矛盾 → 破局 → 归因”**的核心判断，严禁“时代之变/算法之智”等四字空话或纯百科题目。
     - 每章前配 1 张与当前 `StyleTokens` 完全同源的过渡页（用 `engine/design/structural_slides.py` 生成），包含进度指示、章号、核心判断与承上启下引子。
   - **每页文本 4 要素强契约**：`claim`（完整观点句，全篇串联成因果链）+ `reasoning_lines`（2–3 条可直读因果陈述句）+ `evidence_with_scope`（带时间/主体/范围口径的数据）+ `spoken_bridge` & `speaker_notes`（衔接过渡 + 逐字口播稿）。
   - **跑文本对抗性预审**：在画图前先校验逻辑因果链、拦截碎片词条/空话、核查跨页数字口径冲突（如 `4 亿` vs `4.5 亿`、`2500 万` vs `3727 万`）并确保讲稿完整。

2. **Step 2 · 同源风格与自由构图**：
   - **目录与过渡页**：调用 `engine/design/structural_slides.py` 按当前 `StyleTokens` 自动生成（**与正文统一采用亮纸底 `paper`，按 `swiss`/`magazine` 流派使用纯排版多态过渡与 `4:8` / 双栏目录，禁用大灰卡片与粗竖条**，仅首尾封面/封底用 `dark_anchor`）。
   - **锯齿形节奏与原生图表槽位**：通过 `studio_cli.py fit` 获取 `recommended_rhythm`，避免连续高密度页；SVG 内可用 `slot_dataset__<ID>__bar|line|table` 注入原生可编辑图表。
   - **去 AI 味语言转化**：少用 `XXXX：YYYY` 冒号标签体与工整排比，拒绝连续多页“第一重/第二重道理”式说教，用真人汇报的直接陈述句与提问句起标题。
   - **正文与封面页**：直接设计 1280×720 SVG，由 `engine/pptx/svg_adapter.py` 编译为**原生可编辑 DrawingML**；封面只做“主视觉 + 清晰标题 + 一句话副标”，不塞 KPI 和元标签小字。
   - **按 PPT 类型决定配图密度与风格**：
     - **时事政治 / 思政民生（40%–60% 配图）**：**严禁 AI 生图**，必须用真实新闻/开源摄影图；推荐 `kraft-paper` / `indigo-porcelain`。
     - **科技产品 / 发布会（60%–80% 配图）**：推荐 `ikb` / `lemon-green`。
     - **商业财经 / 工程数据 / 学术科研（10%–30% 配图）**：数据图表页严禁铺背景照；需要双击改数用 `engine/pptx/builder.mjs`。
   - **字号级差铁律（`1280×720` SVG 有 `0.75×` 缩放，`px = pt × 1.333`）**：封面 `72–84px`｜巨号 KPI `60–80px`｜L1 论点标题 `38–42px`｜L2 小标 `24–26px`｜正文 `18–21px`｜眉题 `16px`｜来源 `14px`。

3. **Step 3 · 一键编译（含讲稿写入与导出）+ 真机对抗性自审**：
   - 运行 `svg-build --narrative <narrative_plan.json> --render --check-overflow`：
     - 自动把 `speaker_notes` 写入每一页 PPTX 的演讲者备注（杜绝 `notes_len=0`）；
     - 自动导出独立的 `speaker_script.md` 与 `speaker_script.docx`；
     - 自动通过 PowerPoint COM 导出 1080p PNG、`contact_sheet.png` 并检测文本溢出。
   - **对抗性自审**：打开 `contact_sheet.png` 与关键页 PNG，以“第一次拿到 PPT 上台直接念的陌生讲者 + 挑剔设计总监”视角逐页检查可念性、数据口径、0 AI 生图、无遮罩断层、留白与明暗节奏。

## SDK 标准执行入口（Agent-Agnostic 7 大子命令）

外部 Agent 遵循**渐进式加载协议**：先 `catalog` 查索引 → 按需读 `resources/knowledge/*.json` / `references/design_reference_library.json` / `anti_ai_copywriting.md` → `validate` 过文本与素材准入（`political_civic` 严禁 `ai_generated`）→ `compile` → `render` → 看图后 `audit`：

```powershell
# 1. 探测本机能力 & 初始化项目
.venv\Scripts\python.exe scripts\studio_cli.py probe
.venv\Scripts\python.exe scripts\studio_cli.py init --project <project_dir>

# 2. 渐进式查看目录与 Style 预设
.venv\Scripts\python.exe scripts\studio_cli.py catalog --query "anti_ai"

# 3. 契约与反 AI 文案预审（输出统一 issues.json）
.venv\Scripts\python.exe scripts\studio_cli.py validate --project <project_dir>

# 4. 统一编译（自动识别 svg/ 或 IR/spec，注入原生图表与双轨讲稿）
.venv\Scripts\python.exe scripts\studio_cli.py compile --project <project_dir> --style kraft-paper --out <out.pptx>

# 5. COM 真机渲染与 BoundHeight 溢出测量
.venv\Scripts\python.exe scripts\studio_cli.py render --pptx <out.pptx> --out-dir <previews_dir>

# 6. 客观 QA + Anti-AI + 评分（传入外部 Agent 看图后的 --visual-scores JSON 才计算 100 分）
.venv\Scripts\python.exe scripts\studio_cli.py audit --pptx <out.pptx> --project <project_dir>
```
