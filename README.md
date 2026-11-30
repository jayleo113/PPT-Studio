# PPT-Studio

> **第一性原理驱动的 Agent-First 原生 PowerPoint（`.pptx`）生产工作流**  
> 让 AI 模型发挥审美、叙事、文本设计与自由构图能力，程序只负责可靠的原生转换、真实渲染与底线校验——**交付 100% 可双击编辑的 `.pptx`，而不是静态 HTML 或僵硬模板框。**

---

## 核心理念（First Principles）

PPT 生产的本质链路只有三步：

1. **自由构图与专业文本设计**：摆脱“固定矩形框填字”，由 AI 按 4 层信息层级（Action Title + Assertion-Evidence）与 PPT 类型配图策略，直接创作 `1280×720` 自由 SVG、原生图表或真实摄影混排。
2. **高保真原生编译**：将 SVG 转为 PowerPoint 原生可编辑 **DrawingML**，自动完成安全字体映射、东亚字体（`<a:ea>`）防回退修补；遇到复杂滤镜/渐变时自动触发 `2×` 混合光栅底图 + 原生可编辑文本兜底。
3. **真机渲染与对抗性自我验收**：通过本机 **Microsoft PowerPoint COM** 导出 1920×1080 PNG、`contact_sheet.png` 与真实文本框溢出检测；由 AI 站在最挑剔的观众与设计总监立场逐页找茬，不达标直接返工。

---

## 核心特性

- **4 层信息层级与去报告化文本规范**（[AGENTS.md](AGENTS.md) / [SKILL.md](skills/ppt-studio/SKILL.md)）
  - **L0 章节眉题 → L1 论点主标题（Action Title）→ L2 视觉证据（1:1 证明 L1）→ L3 极简短句与来源脚注**。
  - 严禁抽象名词标题、假公式（`A + B = C`）、空泛公文词与自我指涉元标签（如“课堂展示 / 约 15 分钟”）。
- **双视觉体系 × 9 套对比度校验 Style**（[engine/design/styles.py](engine/design/styles.py)）
  - **Style A · 电子杂志风**：`kraft-paper`、`ink-classic`、`indigo-porcelain`、`forest-ink`、`dune`（暖纸中性基底 + `Noto Sans SC` 全字重阶梯 + 单一克制强调色）。
  - **Style B · 瑞士国际主义**：`ikb`（克莱因蓝）、`safety-orange`、`lemon`、`lemon-green`（“越大越细、越小越粗”字重反差 + `#FAFAF8` 纸白 + `1px` 发丝线 + 按字号分离 `accent_display`/`accent_ink`）。
  - 支持 AI 根据主题与受众**全自动匹配风格**，无需用户手动指定。
- **5 大 PPT 类型与真实性配图决策**
  - **时事政治 / 思政民生（40%–60% 配图）**：**严禁 AI 生图**，优先使用真实新闻摄影或开源实景图（如 Wikimedia Commons），拒绝廉价贴纸。
  - **科技产品 / 发布会（60%–80% 配图）**、**商业咨询 / 财经研究（20%–30% 配图）**、**工程架构 / 数据分析（10%–20% 配图）**、**学术科研（按证据需要）**。
- **0.75× 缩放补偿与防宋体回退字体引擎**
  - 精确修正 `1280×720` SVG 到 PowerPoint `13.333×7.5 in`（`540pt` 高）的 `0.75×` 缩放系数（`px = pt × 1.333`），确保投影大屏正文 `≥14pt`、标题与巨数级差鲜明。
  - 智能修补 `<a:ea>` 与安全字体映射，杜绝混排中文回退成老式扁平宋体（`SimSun`）。
- **混合 SVG 编译与素材哈希缓存**
  - [svg_adapter.py](engine/pptx/svg_adapter.py)：常规图形/文本全原生 DrawingML；含 `<filter>` / `<radialGradient>` / `<mask>` / `<clipPath>` 等特性时，自动调用本地 Chrome 无头渲染 `2×` 底层图像并保留顶层 `<text>` 为原生可编辑文本框。
  - [cache.py](engine/assets/cache.py)：按提示词与比例哈希缓存图片，避免重复调用触发 429 限流。

---

## 环境要求与安装

- **操作系统**：Windows（推荐安装 Microsoft PowerPoint 以启用原生 COM 渲染与溢出检测；无 COM 时自动降级至 OpenXML 预览器）
- **Python**：`>= 3.11`
- **Node.js**：`>= 18`（用于 `PptxGenJS` 原生数据图表与表格编译）
- **上游 SVG 编译器依赖**：[`hugohe3/ppt-master`](https://github.com/hugohe3/ppt-master)（MIT License）

### 1. 克隆本仓库与依赖

```powershell
git clone https://github.com/<your-username>/PPT-Studio.git
cd PPT-Studio

# 安装 Python 依赖
python -m venv .venv
.venv\Scripts\pip.exe install -e .

# 安装 Node 依赖（用于原生图表/表格模块）
npm install

# 拉取上游 SVG->DrawingML 编译引擎（MIT）
git clone --depth 1 https://github.com/hugohe3/ppt-master.git vendor\ppt-master
```

> 也可通过环境变量 `PPT_MASTER_CONVERTER` 指定本机已有的 `svg_to_pptx.py` 绝对路径。

### 2. 推荐本机字体

建议在 Windows 本机安装免费开源的 **思源黑体（Noto Sans SC，含 Thin / Light / Regular / Medium / Black 全字重）** 与 **思源宋体（Noto Serif SC）**，以获得最佳排版级差与跨页一致性。

---

## 快速开始（3 步闭环）

```powershell
# 1. 探测本机能力（PowerPoint COM / Node / Python）并查看内置 Style
.venv\Scripts\python.exe scripts\studio_cli.py probe
.venv\Scripts\python.exe scripts\studio_cli.py styles

# 2. 一键编译 1280×720 SVG -> 原生 .pptx -> PowerPoint COM 1080p 渲染 -> 溢出检测
.venv\Scripts\python.exe scripts\studio_cli.py svg-build `
  --project projects\my-deck `
  --svg-subdir svg `
  --out projects\my-deck\my-deck.pptx `
  --render --check-overflow

# 3. 运行单元测试
.venv\Scripts\python.exe -m pytest -q
```

---

## 配合 AI Agent 使用（直接复制模板）

将本仓库设为工作区，或将下方提示词发给任意具备文件与终端权限的 AI Agent（如 Antigravity / Claude Code / Codex）：

```text
请进入 <PPT_STUDIO_ROOT>，先完整阅读 AGENTS.md 与 skills\ppt-studio\SKILL.md。
基于【你的主题/资料】，为【目标受众】制作一套【页数】页的演示文稿，输出到 projects\<project_name>\。
要求：
1. 严格遵循第一性原理、4 层信息层级（Action Title + Assertion-Evidence）与 0.75× SVG 字号补偿；
2. 读取 engine\design\styles.py 自主选定最合适的 Style，按 PPT 类型决定配图密度（时事政治/民生类严禁 AI 生图，使用开源真实摄影）；
3. 运行 .venv\Scripts\python.exe scripts\studio_cli.py svg-build --project projects\<project_name> --svg-subdir svg --out projects\<project_name>\<project_name>.pptx --render --check-overflow；
4. 保证 overflow 为 PASS，并亲自查看 previews\contact_sheet.png 与关键页 PNG 完成“对抗性自我验收”后再交付。
```

---

## 目录结构

```text
PPT-Studio/
├── AGENTS.md                   # 第一性原理、文本设计、配图策略与对抗性自我验收核心框架
├── skills/ppt-studio/SKILL.md  # Agent 技能入口与 3 步闭环执行指南
├── scripts/studio_cli.py       # 统一 CLI（probe / styles / svg-build / build / render / qa / revise）
├── engine/
│   ├── design/styles.py        # Style A（杂志风）× Style B（瑞士风）9 套语义色板与字体阶梯
│   ├── pptx/svg_adapter.py     # SVG 字体归一化 + 2× 混合光栅兜底 + ppt-master 编译适配
│   ├── pptx/template_manager.py# 智能 <a:ea> 中文字体修补与母版解析
│   ├── pptx/builder.mjs        # PptxGenJS 原生可编辑数据图表/表格引擎
│   ├── assets/cache.py         # 提示词哈希本地素材缓存
│   ├── powerpoint-com/         # PowerPoint COM 1080p 导出与 measure_overflow.ps1
│   └── rendering/              # 双轨渲染器与 contact_sheet 生成
├── validators/                 # 证据一致性、叙事、工程 QA 与反 AI 审美校验
└── tests/                      # 端到端与模块回归测试
```

---

## 上游项目致谢与借鉴说明（Acknowledgments & Attribution）

PPT-Studio 的设计思想与核心转换能力深度受益于以下优秀开源项目与演示方法论，在此郑重致谢并清晰标明借鉴边界：

| 项目 / 来源 | 许可证 | 借鉴与集成内容 |
|---|---|---|
| **[hugohe3/ppt-master](https://github.com/hugohe3/ppt-master)** | MIT | **核心引擎集成**：[svg_adapter.py](engine/pptx/svg_adapter.py) 直接调用其 `svg_to_pptx.py` 将自由创作的 SVG 编译为原生可编辑 PowerPoint DrawingML，并借鉴其“AI 自由构图 SVG”的技术路线。 |
| **[op7418/guizang-ppt-skill](https://github.com/op7418/guizang-ppt-skill)** | Open Source | **视觉体系与排版思想借鉴**：[styles.py](engine/design/styles.py) 深度借鉴了其 **Style A（电子杂志 × 电子墨水）与 Style B（瑞士国际主义）双视觉系统**、经过对比度校验的语义 Token 分离（`accent_display` / `accent_ink`），以及“越大越细、越小越粗”的瑞士字重阶梯，并将其重构适配为可双击编辑的原生 `.pptx` 工作流。 |
| **SlidePoise** | — | **工作方式启发**：借鉴其 Creative Director 自主艺术指导思路，用设计原则引导模型思考而非死板坐标模板。 |
| **PPTAgent** | — | **质量闭环启发**：借鉴其 Render → Review → Rework 的真实渲染多轮审查思想，演进为本项目的 PowerPoint COM 真机对抗性自我验收门禁。 |
| **McKinsey & Duarte 方法论** | — | **文本与层级启发**：借鉴 Action Title（论点型标题）、Assertion-Evidence（断言-证据法）与 3 秒扫读原则，建立去报告化的 4 层演示信息层级。 |

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。使用上游集成组件（如 `ppt-master`）时，请同时遵守其各自仓库的 MIT 开源许可条款。
