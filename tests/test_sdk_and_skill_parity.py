"""Verify that skills/ppt-studio/ works 100% standalone when copied out of the repo, with zero quality loss vs outer repo."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.pptx.svg_adapter import PPT_MASTER_CONVERTER, is_svg_to_pptx_available


def _prepare_sample_project(proj: Path) -> None:
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "project_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": proj.name,
                "title": "Parity Test Deck",
                "deck_type": "engineering_data",
                "style": "style-b-swiss",
                "ea_font": "Noto Sans SC",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (proj / "narrative_plan.json").write_text(
        json.dumps(
            {
                "deck_title": "算力集群液冷改造",
                "core_thesis": "液冷将单机柜功率密度提升 3.6 倍并压低 PUE",
                "deck_type": "engineering_data",
                "mode": "speakable",
                "style": "ikb",
                "target_duration_minutes": 4,
                "slides": [
                    {
                        "slide": 1,
                        "role": "cover",
                        "claim": "液冷是高密算力集群的必然选择",
                        "layout_archetype": "hero_statement",
                        "speaker_notes": "开场直接给出核心结论：风冷已触及单机柜 18kW 上限。",
                        "duration_sec": 45,
                    },
                    {
                        "slide": 2,
                        "role": "content",
                        "claim": "冷板式液冷在同等机房面积下降低能耗 22%",
                        "layout_archetype": "data_matrix_spread",
                        "reasoning_lines": ["对比风冷与液冷实测数据"],
                        "evidence_with_scope": "2026 华东测试中心实测",
                        "spoken_bridge": "我们来看一组机房实测对比。",
                        "speaker_notes": "重点看 PUE 从 1.45 降到 1.12，单机柜功率提升到 65kW。",
                        "duration_sec": 75,
                    },
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (proj / "asset_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": proj.name,
                "assets": [
                    {
                        "asset_id": "TBL1",
                        "source_type": "programmatic_chart",
                        "output_path": "dataset_registry.json#DS_TBL",
                        "editability": "native",
                        "license": {"status": "verified"},
                    }
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (proj / "dataset_registry.json").write_text(
        json.dumps(
            {
                "datasets": [
                    {
                        "dataset_id": "DS_TBL",
                        "rows": [
                            ["方案", "PUE", "单机柜功率"],
                            ["风冷", "1.45", "18 kW"],
                            ["液冷", "1.12", "65 kW"],
                        ],
                    }
                ]
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    svg_dir = proj / "svg"
    svg_dir.mkdir(parents=True, exist_ok=True)
    (svg_dir / "slide-01.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
        '<rect x="0" y="0" width="1280" height="720" fill="#FFFFFF"/>'
        '<text x="80" y="220" font-size="40" font-family="Noto Sans SC" fill="#111827">液冷是高密算力集群的必然选择</text>'
        "</svg>",
        encoding="utf-8",
    )
    (svg_dir / "slide-02.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
        '<rect x="0" y="0" width="1280" height="720" fill="#FFFFFF"/>'
        '<text x="80" y="80" font-size="28" font-family="Noto Sans SC" fill="#111827">冷板式液冷降低能耗 22%</text>'
        '<rect id="slot_dataset__DS_TBL__table" x="80" y="150" width="1120" height="420" fill="none"/>'
        "</svg>",
        encoding="utf-8",
    )


def _deck_metrics(pptx_path: Path) -> dict:
    prs = Presentation(str(pptx_path))
    text_boxes = 0
    tables = 0
    charts = 0
    notes = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if getattr(shape, "has_table", False):
                tables += 1
            elif getattr(shape, "has_chart", False):
                charts += 1
            elif getattr(shape, "has_text_frame", False) and shape.text_frame.text.strip():
                text_boxes += 1
        notes.append(slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else "")
    return {
        "slides": len(prs.slides),
        "text_boxes": text_boxes,
        "tables": tables,
        "charts": charts,
        "notes": notes,
    }


def test_isolated_skill_zero_loss_parity(tmp_path: Path):
    isolated_skill = tmp_path / "external_agent_workspace" / "ppt-studio"
    shutil.copytree(ROOT / "skills" / "ppt-studio", isolated_skill)

    proj_iso = tmp_path / "proj_isolated"
    proj_outer = tmp_path / "proj_outer"
    _prepare_sample_project(proj_iso)
    _prepare_sample_project(proj_outer)

    py = sys.executable
    iso_cli = str(isolated_skill / "scripts" / "studio_cli.py")
    outer_cli = str(ROOT / "scripts" / "studio_cli.py")

    env_iso = os.environ.copy()
    env_iso.pop("PYTHONPATH", None)
    if is_svg_to_pptx_available():
        env_iso["PPT_MASTER_CONVERTER"] = str(PPT_MASTER_CONVERTER)

    # 1. Validate parity
    val_iso = json.loads(
        subprocess.run([py, iso_cli, "validate", "--project", str(proj_iso)], capture_output=True, text=True, check=True, env=env_iso, cwd=str(tmp_path)).stdout
    )
    val_outer = json.loads(
        subprocess.run([py, outer_cli, "validate", "--project", str(proj_outer)], capture_output=True, text=True, check=True).stdout
    )
    assert val_iso["issues"] == val_outer["issues"]
    assert (proj_iso / "issues.json").exists()

    # 2. Compile + speaker notes + .md/.docx scripts parity
    out_iso = proj_iso / "deck.pptx"
    out_outer = proj_outer / "deck.pptx"
    if is_svg_to_pptx_available():
        subprocess.run([py, iso_cli, "compile", "--project", str(proj_iso), "--out", str(out_iso)], capture_output=True, text=True, check=True, env=env_iso, cwd=str(tmp_path))
        subprocess.run([py, outer_cli, "compile", "--project", str(proj_outer), "--out", str(out_outer)], capture_output=True, text=True, check=True)
        assert (proj_iso / "speaker_script.md").exists()
        assert (proj_iso / "speaker_script.docx").exists()
        assert (proj_outer / "speaker_script.md").exists()
        assert (proj_outer / "speaker_script.docx").exists()
    else:
        # Fallback when ppt-master is not cloned (e.g. CI): verify isolated native slot + notes + script parity
        for p_dir, out_p, script_root in [
            (proj_iso, out_iso, isolated_skill / "scripts"),
            (proj_outer, out_outer, ROOT / "skills" / "ppt-studio" / "scripts"),
        ]:
            code = (
                f"import json, sys; sys.path.insert(0, {repr(str(script_root))}); "
                "from pptx import Presentation; from pptx.util import Inches; "
                "from svg_adapter import inject_native_chart_slots; "
                "from script_exporter import load_narrative_plan, apply_speaker_notes_to_pptx, export_speaker_scripts; "
                f"prs = Presentation(); prs.slide_width = Inches(13.3333); prs.slide_height = Inches(7.5); "
                "s1 = prs.slides.add_slide(prs.slide_layouts[6]); s1.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(1)).text_frame.text = '液冷是高密算力集群的必然选择'; "
                "s2 = prs.slides.add_slide(prs.slide_layouts[6]); s2.shapes.add_textbox(Inches(1), Inches(0.6), Inches(8), Inches(0.8)).text_frame.text = '冷板式液冷降低能耗 22%'; "
                f"prs.save({repr(str(out_p))}); "
                f"ds = {{d['dataset_id']: d for d in json.loads(open({repr(str(p_dir / 'dataset_registry.json'))}, encoding='utf-8').read())['datasets']}}; "
                f"inject_native_chart_slots({repr(str(out_p))}, __import__('pathlib').Path({repr(str(p_dir / 'svg'))}), ds, style_name='ikb'); "
                f"plan = load_narrative_plan({repr(str(p_dir / 'narrative_plan.json'))}); "
                f"apply_speaker_notes_to_pptx({repr(str(out_p))}, plan); "
                f"export_speaker_scripts(plan, {repr(str(p_dir))});"
            )
            subprocess.run([py, "-c", code], check=True, cwd=str(tmp_path))

    m_iso = _deck_metrics(out_iso)
    m_outer = _deck_metrics(out_outer)
    assert m_iso == m_outer
    assert m_iso["tables"] == 1
    assert m_iso["text_boxes"] >= 2
    assert any("PUE" in n for n in m_iso["notes"])

    # 3. Audit + honest rubric gate parity
    aud_iso = json.loads(
        subprocess.run([py, iso_cli, "audit", "--pptx", str(out_iso), "--project", str(proj_iso)], capture_output=True, text=True, check=True, env=env_iso, cwd=str(tmp_path)).stdout
    )
    aud_outer = json.loads(
        subprocess.run([py, outer_cli, "audit", "--pptx", str(out_outer), "--project", str(proj_outer)], capture_output=True, text=True, check=True).stdout
    )
    assert aud_iso["rubric"]["deterministic_score"] == aud_outer["rubric"]["deterministic_score"]
    assert aud_iso["rubric"]["visual_review"]["status"] == "pending_agent_visual_review"
    assert aud_iso["rubric"]["passed_90_bar"] is False
    assert aud_iso["issues"]["issues"] == aud_outer["issues"]["issues"]
