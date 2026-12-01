from pathlib import Path
import json
import zipfile

from pptx import Presentation

from engine.design.structural_slides import TocChapter, render_toc_svg, render_transition_svg
from engine.pptx.script_exporter import apply_speaker_notes_to_pptx, export_speaker_scripts
from validators.narrative_validator import validate_narrative_plan


def test_structural_toc_and_transition_svgs_match_style() -> None:
    toc = render_toc_svg(
        "kraft-paper",
        "一份外卖的 30 分钟：从效率跑赢到制度护航",
        [
            TocChapter("01", "民生与效率：6.3 亿人的 30 分钟从何而来", "基建与调度如何撑起日常履约"),
            TocChapter("02", "效率的代价：当算法只算最快，谁来扛风险", "单向极致效率如何倒逼骑手闯灯"),
        ],
        slide_num=2,
        total_slides=12,
    )
    assert "#F7F5F0" in toc
    assert "01" in toc and "02" in toc

    trans = render_transition_svg(
        "kraft-paper",
        chapter_index=2,
        chapter_title="效率的代价：当算法只算最快，谁来扛风险",
        bridge_line="接下来我们看，纯粹追求最快是怎么把风险转嫁给一线骑手的。",
        all_chapter_numbers=["01", "02", "03", "04"],
        slide_num=5,
        total_slides=12,
    )
    assert "#F7F5F0" in trans
    assert "#EFECE6" not in trans
    assert "#B45309" in trans


def test_validate_narrative_plan_rejects_fragments_and_passes_clean(tmp_path: Path) -> None:
    bad_plan = tmp_path / "bad.json"
    bad_plan.write_text(
        json.dumps(
            {
                "deck_title": "测试",
                "core_thesis": "主线",
                "mode": "speakable",
                "slides": [
                    {"role": "cover", "claim": "封面", "speaker_notes": "开场"},
                    {"role": "toc", "claim": "目录", "chapters": [{"number": "01", "title": "时代之变"}], "speaker_notes": "目录"},
                    {"role": "transition", "claim": "算法之智", "speaker_notes": "过渡", "spoken_bridge": "过渡"},
                    {"role": "content", "claim": "观点", "reasoning_lines": ["毫秒级匹配 · 买药生鲜全覆盖"], "speaker_notes": "正文", "spoken_bridge": "承接"},
                    {"role": "closing", "claim": "结语", "speaker_notes": "致谢"},
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    bad_res = validate_narrative_plan(bad_plan)
    assert bad_res["status"] == "FAIL"
    rules = {i["rule"] for i in bad_res["issues"]}
    assert "empty-four-char-toc" in rules
    assert "empty-four-char-transition" in rules
    assert "fragmented-bullet-copy" in rules


def test_script_exporter_writes_notes_md_and_valid_docx(tmp_path: Path) -> None:
    prs = Presentation()
    prs.slides.add_slide(prs.slide_layouts[6])
    pptx_path = tmp_path / "demo.pptx"
    prs.save(str(pptx_path))

    plan = {
        "deck_title": "测试演示",
        "core_thesis": "测试主线",
        "audience": "课堂师生",
        "slides": [
            {
                "role": "cover",
                "claim": "一份外卖的 30 分钟",
                "spoken_bridge": "各位老师同学大家好。",
                "speaker_notes": "今天我们从一份外卖的 30 分钟讲起。",
                "evidence_with_scope": "CNNIC 第 57 次报告（2025.12）",
                "duration_sec": 30,
            }
        ],
    }
    res = apply_speaker_notes_to_pptx(pptx_path, plan)
    assert res["notes_written"] == 1
    prs2 = Presentation(str(pptx_path))
    assert "一份外卖的 30 分钟" in prs2.slides[0].notes_slide.notes_text_frame.text

    scripts = export_speaker_scripts(plan, tmp_path)
    assert Path(scripts["markdown"]).exists()
    docx_path = Path(scripts["docx"])
    assert docx_path.exists()
    with zipfile.ZipFile(docx_path) as zf:
        assert "word/document.xml" in zf.namelist()
