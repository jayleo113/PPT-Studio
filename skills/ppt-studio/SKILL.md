---
name: ppt-studio
description: Thinking framework and native PowerPoint production toolkit. Guides the agent from audience/evidence clarity to free-form visual composition (SVG->DrawingML, native charts/tables, or photography), safe Windows typography/colors, and real PowerPoint COM visual inspection.
---

# PPT-Studio 思考与制作指南

## 思考流程（先想清楚，再挑工具）

1. **定主线与 4 层信息层级（Action Title + Assertion-Evidence）**：
   - **L1 论点标题**：每页主标题必须是完整观点句（回答“所以呢？”），严禁用“市场现状”“实体基建支撑”等抽象名词当标题；所有页 L1 连读即完整逻辑链。
   - **去报告化铁律**：① 封面副标题不堆砌多概念；② 禁止把解释性文字凑成 `A + B = C` 假公式；③ 砍掉“激发…活力”“协同演进”等空泛公文词与“课堂展示/约 XX 分钟”元标签；④ 正文每条 ≤16 字，把完整解释留给口头演讲，数据必须联网核验并标明出处。
2. **自由选构图，不填死板框**：
   - **视觉/排版/信息图页（默认首选）**：直接设计 1280×720 SVG（杂志编辑风、时间轴、架构分流、对比表均可），通过 `engine/pptx/svg_adapter.py` 编译为**原生可编辑 DrawingML**（自动映射安全字体并注入 `<a:ea>`）。
   - **按 PPT 类型决定配图密度（先分类，再配图，宁缺毋滥）**：
     - **时事政治 / 思政民生（40%–60% 配图）**：**严禁 AI 生图**，必须选用真实新闻/开源摄影图（城市建设、劳动者、民生现场），拒绝廉价红绸贴纸。
     - **科技产品 / 发布会（60%–80% 配图）**：产品渲染大片、剖面/实景图为主视觉。
     - **商业财经 / 工程数据 / 学术科研（10%–30% 配图）**：仅封面/场景锚点用图；数据图表、三线表与算法架构页**严禁铺背景照片**。
     - **混排与取图**：优先**半屏分栏**，全屏叠字加暗色遮罩（`fill-opacity: 0.72–0.86`）；先查 `engine/assets/cache.py`，遇 429 限流改用高密度信息图并如实告知。
   - **强数据可编辑页**：需要交付后直接在 Excel/PPT 内改数时，使用 `engine/pptx/builder.mjs` 生成原生图表/瀑布图/表格（深底页须同步切换 `axisLabelColor` / `legendColor`）。
3. **自动选定 Style 与字体阶梯（默认由 AI 自主决策，不要让用户选，见 `engine/design/styles.py`）**：
   - **Style A · 电子杂志风**（商业/行业观察选 `kraft-paper`/`ink-classic`，科研选 `indigo-porcelain`，能源/生态选 `forest-ink`，设计/人文选 `dune`）：全套 `Noto Sans SC` 字重阶梯（`Black` 标题 / `Medium` 小标 / 常规或 `Light` 正文）+ `Segoe UI` 数字（最多 2 种字体，避免黑体正文混宋体数字）。
   - **Style B · 瑞士国际主义**（AI/科技/数据默认 `ikb`，工业/硬核选 `safety-orange`，消费/创意选 `lemon`/`lemon-green`）：遵循**“越大越细、越小越粗”**——超大标题与巨数用 `Noto Sans SC Thin`/`Light` 与 `Segoe UI Light`，正文 `Noto Sans SC`，小标签 `Segoe UI Semibold`；纸白 `#FAFAF8` + 单一高饱和锚点色（小字自动用加深版 `accent_ink` 保证可读）。
   - **字号级差铁律（`1280×720` SVG 有 `0.75×` 缩放，必须按 `px = pt × 1.333` 放大写）**：封面 `76px`｜巨号 KPI `68–80px`｜内页 L1 论点标题 `40–44px`｜L2 小标题 `24–26px`｜L3 正文 `20–22px`（即 PPT `15–16.5pt`）｜眉题 `16px`｜来源 `14px`。用 `1px` 发丝线与 35–45% 负空间组织层级。
4. **3 步极短闭环（协同不拖沓）**：
   - **Step 1（定调与取料）**：`probe` + `styles` 选风格；需配图时先查 `engine/assets/cache.py`（命中直接复用，若生图遇 429 限流则立即改用高密度信息图或几何构图，禁止静默降级）。
   - **Step 2（创作与一键编译质检）**：自由设计 1280×720 SVG（复杂渐变/滤镜由 `svg_adapter.py` 自动 2× 混合保真、文字保留原生可编辑），跑一条 `svg-build --render --check-overflow` 完成编译 + 渲染 + 溢出检测。
   - **Step 3（对抗性自我验收，不达标不交稿）**：查看 `contact_sheet.png` 与关键页 PNG，逐页过 4 条硬杠：① **文本减法**（封面无 KPI/口号、全 L1 观点句、删掉无损信息的冗余字）；② **字号与字体**（折算后正文 ≥14pt、KPI ≥1.5× 标题、无扁平宋体回退）；③ **图像真实与干净**（时政民生 0 AI 图、无糊图/遮罩断层、不压数据图）；④ **3 秒焦点与留白**。零溢出 ≠ 合格，发现任何细节瑕疵直接改单页 SVG 重跑。

## 常用执行入口

```powershell
# 1. 探测本机能力 & 查看可选 Style (magazine / swiss)
.venv\Scripts\python.exe scripts\studio_cli.py probe
.venv\Scripts\python.exe scripts\studio_cli.py styles

# 2. 一键完成：SVG 混合编译 -> 原生 DrawingML PPTX -> PowerPoint COM 1080p 渲染 -> 溢出检测
.venv\Scripts\python.exe scripts\studio_cli.py svg-build --project <project_dir> --svg-subdir svg --out <out.pptx> --render --check-overflow
```
