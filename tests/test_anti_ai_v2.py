from __future__ import annotations

import json
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches

from engine.assets.router import render_trend_panel_from_dataset
from engine.design.pacing import fit_deck_volume, plan_slide_rhythm
from engine.design.structural_slides import TocChapter, _wrap_cjk_lines, render_toc_svg, render_transition_svg
from engine.design.styles import resolve_style_for_design_system
from engine.pptx.svg_adapter import _extract_text_nodes_recursive, inject_native_chart_slots
from validators.anti_ai_critic import analyze_anti_ai
from validators.narrative_validator import validate_narrative_plan


def test_polymorphic_transitions_and_asymmetric_toc() -> None:
    trans_mag = render_transition_svg(
        "kraft-paper",
        chapter_index=1,
        chapter_title="外卖是怎么变成日常基础设施的",
        bridge_line="从门缝传单到半小时全城送达。",
        all_chapter_numbers=["01", "02", "03", "04"],
        slide_num=3,
        total_slides=12,
    )
    assert 'width="1152" height="430"' not in trans_mag
    assert "#EFECE6" not in trans_mag

    trans_swiss = render_transition_svg(
        "ikb",
        chapter_index=2,
        chapter_title="算力能耗与液冷拐点",
        bridge_line="从风冷极限转向直接液冷。",
        all_chapter_numbers=["01", "02", "03"],
        slide_num=5,
        total_slides=10,
    )
    assert 'font-size="112"' in trans_swiss
    assert 'font-weight="300"' in trans_swiss

    toc_3 = render_toc_svg(
        "ikb",
        headline="三步看懂智算底座演进",
        chapters=[
            TocChapter("01", "资本开支扩张", "Big-4 指引超 $740B"),
            TocChapter("02", "电网并网瓶颈", "变电站排队 36–60 个月"),
            TocChapter("03", "液冷成为标配", "GB200 单柜 132 kW"),
        ],
        slide_num=2,
        total_slides=10,
    )
    assert 'x1="452"' in toc_3

    toc_4_mag = render_toc_svg(
        "kraft-paper",
        headline="顺着一份外卖看清四个问题",
        chapters=[
            TocChapter("01", "外卖如何成为日常", "用户与骑手规模"),
            TocChapter("02", "后台如何压缩时间", "路网与 12 分钟骑行"),
            TocChapter("03", "制度如何改回正轨", "算法取中与新职伤"),
            TocChapter("04", "效率与安全如何兼得", "有效市场与有为政府"),
        ],
        slide_num=2,
        total_slides=12,
    )
    assert 'x1="636"' in toc_4_mag


def test_mixed_cjk_latin_visual_width_wrapping() -> None:
    mixed = "18 家重点平台完成 2026 Q4 算法协商协议"
    lines = _wrap_cjk_lines(mixed, max_units=20.0)
    # Latin/digits count as 0.56 width, so this fits cleanly on 1 line without premature wrap
    assert len(lines) == 1

    long_mixed = "截至 2026 年 11 月 10 日，18 家重点平台全部完成算法协商并覆盖超 2500 万名劳动者"
    wrapped = _wrap_cjk_lines(long_mixed, max_units=20.0)
    assert len(wrapped) >= 2


def test_sawtooth_rhythm_and_fit_deck_volume() -> None:
    rhythm = plan_slide_rhythm(12, "political_civic")
    assert len(rhythm) == 12
    for i in range(1, len(rhythm)):
        assert rhythm[i]["layout_archetype"] != rhythm[i - 1]["layout_archetype"]
        assert not (rhythm[i]["density"] == "high" and rhythm[i - 1]["density"] == "high")
    for w in range(0, len(rhythm), 4):
        window = rhythm[w : w + 4]
        if len(window) == 4:
            assert any(item["density"] == "low" and item["whitespace_min"] >= 0.50 for item in window)

    fitted = fit_deck_volume("political_civic", 10.0)
    assert "recommended_rhythm" in fitted
    assert len(fitted["recommended_rhythm"]) >= 6


def test_validator_and_anti_ai_critic_v2(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(
        json.dumps(
            {
                "deck_title": "测试",
                "core_thesis": "主线",
                "mode": "speakable",
                "slides": [
                    {"role": "cover", "claim": "封面", "speaker_notes": "开场"},
                    {
                        "role": "toc",
                        "claim": "目录",
                        "chapters": [{"number": "01", "title": "时代之变：新业态崛起"}],
                        "speaker_notes": "目录",
                    },
                    {"role": "transition", "claim": "制度之治：规则重构", "speaker_notes": "过渡", "spoken_bridge": "过渡"},
                    {
                        "role": "content",
                        "claim": "第一重道理：坚持以人民为中心",
                        "layout_archetype": "kpi_anchor",
                        "reasoning_lines": ["算力竞赛拼的不仅是芯片参数，更是电网底座"],
                        "speaker_notes": "值得注意的是，这里标志着行业开启了新篇章。",
                        "spoken_bridge": "承接",
                    },
                    {
                        "role": "closing",
                        "claim": "结语",
                        "layout_archetype": "kpi_anchor",
                        "speaker_notes": "值得注意的是，大家再看这里。",
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    res = validate_narrative_plan(plan_path)
    assert res["status"] == "FAIL"
    rules = {i["rule"] for i in res["issues"]}
    assert "repeated-colon-label-cliche" in rules
    assert "repeated-adjacent-layout-archetype" in rules
    assert "ai-antithesis-cliche" in rules
    assert "ai-mechanical-transition" in rules
    assert "ai-grandiose-elevation" in rules

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    for i in range(3):
        sh = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.4 + i * 4.2), Inches(1.8), Inches(3.9), Inches(5.3))
        sh.fill.solid()
    tb = s1.shapes.add_textbox(Inches(0.4), Inches(0.3), Inches(12.5), Inches(1.4))
    tb.text_frame.text = "执行摘要：组合拳全面落地\n" + ("这是超长纯文本测试。" * 22)

    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    tb2 = s2.shapes.add_textbox(Inches(0.6), Inches(0.5), Inches(12.0), Inches(1.0))
    tb2.text_frame.text = "第二部分：底层逻辑分析"

    pptx_path = tmp_path / "critic.pptx"
    prs.save(str(pptx_path))
    report = analyze_anti_ai(pptx_path)
    found_rules = {f["rule"] for f in report["findings"]}
    assert "sharp-card-grid-cliche" in found_rules
    assert "wall-of-text" in found_rules
    assert "low-whitespace-breathing-room" in found_rules
    assert "ai-cliche-copy-on-slide" in found_rules
    assert "repeated-colon-label-cliche" in found_rules


def test_recursive_group_text_extraction_and_native_chart_slot(tmp_path: Path) -> None:
    svg_xml = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720">
  <rect width="1280" height="720" fill="#F7F5F0"/>
  <g transform="translate(100, 50)">
    <g transform="translate(20, 30)">
      <text x="10" y="20">Nested Label</text>
    </g>
  </g>
  <rect id="slot_dataset__DS1__bar" x="120" y="180" width="600" height="360" fill="#EFECE6"/>
</svg>"""
    root = etree.fromstring(svg_xml.encode("utf-8"))
    texts = _extract_text_nodes_recursive(root)
    assert len(texts) == 1
    assert float(texts[0].get("x")) == 130.0
    assert float(texts[0].get("y")) == 100.0

    svg_dir = tmp_path / "svg"
    svg_dir.mkdir()
    (svg_dir / "slide_01.svg").write_text(svg_xml, encoding="utf-8")

    prs = Presentation()
    prs.slide_width = Inches(13.3333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(120 * 13.3333 / 1280.0),
        Inches(180 * 7.5 / 720.0),
        Inches(600 * 13.3333 / 1280.0),
        Inches(360 * 7.5 / 720.0),
    )
    pptx_path = tmp_path / "slot.pptx"
    prs.save(str(pptx_path))

    datasets = {
        "DS1": {
            "labels": ["2024", "2025", "2026"],
            "series": [{"name": "Revenue", "values": [10, 20, 35]}],
        }
    }
    count = inject_native_chart_slots(pptx_path, svg_dir, datasets, style_name="kraft-paper")
    assert count == 1
    prs_after = Presentation(str(pptx_path))
    assert any(sh.has_chart for sh in prs_after.slides[0].shapes)


def test_transparent_style_matched_trend_chart(tmp_path: Path) -> None:
    assert resolve_style_for_design_system("academic-defense") == "indigo-porcelain"
    assert resolve_style_for_design_system("engineering-technical") == "ikb"

    out_png = tmp_path / "trend.png"
    ds = {
        "title": "Sample Trend",
        "labels": ["Q1", "Q2", "Q3"],
        "series": [{"name": "Users", "values": [120, 180, 240], "unit": "M"}],
    }
    render_trend_panel_from_dataset(ds, out_png, style_name="kraft-paper")
    assert out_png.exists()
    with Image.open(out_png) as img:
        assert img.mode == "RGBA"
        # Top-left corner pixel must be transparent (alpha == 0)
        assert img.getpixel((0, 0))[3] == 0
