# PPT-Studio 专业设计参考库索引

本参考库记录了来自 **Apple Keynote、Nature/Science 期刊、瑞士国际主义平面设计（Josef Müller-Brockmann）、管理咨询（McKinsey/BCG）、机构金融研究（FT/投行研报）及高端杂志（Monocle/Kinfolk）** 的结构化视觉语言分析，而非仅收集截图。

## 核心设计指标对照

| 参考体系 | 对应设计系统 | 留白比例 | 标题/正文字号比 | 色彩比例 | 构图重心与节奏 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Apple Product Keynote | `apple-minimalism` | 45%–70% | 3.2x | 85% 黑/白 + 12% 银灰 + 3% 单点亮色 | 单页单焦点，深浅舞台交替 |
| Nature / Science Figures | `scientific-editorial` | 28%–42% | 1.8x | 82% 纯白 + 13% 深灰 + 5% 临床强调色 | `a/b/c` 多面板实证 + 结论标题 |
| Swiss Typography Grid | `swiss-typography` | 35%–55% | 3.0x+ | 80% 暖米白 + 15% 墨黑 + 5% 瑞士红 | 12列非对称网格，左对齐 + 极细分割线 |
| Consulting Executive Deck | `corporate-strategy` | 24%–38% | 1.7x | 78% 纯白 + 14% 深海蓝 + 8% 钴蓝焦点 | 结论先行 Action Title + MECE 分栏 |
| Institutional Financial | `financial-research` | 22%–34% | 1.8x | 80% 暖象牙 + 14% 炭黑 + 6% 酒红/深蓝 | 衬线标题 + 右对齐表格 + 数据脚注 |
| Editorial Magazine | `editorial-magazine` | 34%–50% | 2.0x | 80% 纸张暖白 + 14% 炭黑 + 6% 陶土/森绿 | 大图裁切 + 引言跨栏 + 叙事呼吸感 |

## 版权与使用规范

- 本目录中的分析数据均为**版式结构、网格比例与色彩/字体规律的抽象总结**，不包含受版权保护的第三方专有字体文件、商标或商业图片。
- 所有本地字体均映射至 Windows 已安装合法字体（`Georgia`, `Segoe UI`, `Arial`, `Consolas`, `Microsoft YaHei UI`, `Noto Sans SC`）。
- 用户若提供自有 `.pptx` / `.potx` 模板，可使用 `engine/pptx/template_manager.py inspect <file.pptx>` 提取母版与占位符规范并生成 `custom-reference` 配置。
