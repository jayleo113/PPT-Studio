"""SDK protocol tests: schemas, honest rubric gate, unified issues.json, native table slots, asset policy, and CLI."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import jsonschema
from pptx import Presentation
from pptx.util import Inches

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.pptx.svg_adapter import inject_native_chart_slots
from validators.issue_reporter import build_unified_issues
from validators.narrative_validator import validate_asset_manifest
from validators.rubric_scorer import score_deck


def test_sdk_schemas_validate_narrative_and_asset_manifest(tmp_path: Path):
    np_schema = json.loads((ROOT / "schemas" / "narrative_plan.schema.json").read_text(encoding="utf-8"))
    am_schema = json.loads((ROOT / "schemas" / "asset_manifest.schema.json").read_text(encoding="utf-8"))

    narrative_plan = {
        "deck_title": "AI 算力底座演进",
        "core_thesis": "能效比决定集群扩展上限",
        "deck_type": "engineering_data",
        "mode": "speakable",
        "style": "style-b-swiss",
        "target_duration_minutes": 10,
        "slides": [
            {
                "role": "cover",
                "claim": "能效比决定集群扩展上限",
                "layout_archetype": "hero_statement",
                "reasoning_lines": ["单卡功耗突破 1kW，散热成为首要瓶颈"],
                "evidence_with_scope": "2026 集群实测：液冷降低 PUE 至 1.12",
                "spoken_bridge": "先看一组真实机房的能耗账。",
                "speaker_notes": "开场直接给出核心结论与实测数据。",
                "duration_sec": 60,
                "chapters": [{"number": "01", "title": "引言"}],
            }
        ],
    }
    jsonschema.validate(instance=narrative_plan, schema=np_schema)

    asset_manifest = {
        "schema_version": "1.0",
        "project_id": "sdk-test",
        "assets": [
            {
                "asset_id": "A1",
                "source_type": "programmatic_chart",
                "output_path": "assets/trend.png",
                "editability": "native",
                "license": {"status": "verified"},
                "provenance": "dataset:DS1",
            }
        ],
    }
    jsonschema.validate(instance=asset_manifest, schema=am_schema)


def test_honest_rubric_gate_pending_until_visual_scores(tmp_path: Path):
    pptx_path = tmp_path / "clean.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    tb = slide.shapes.add_textbox(Inches(0.8), Inches(0.8), Inches(10.0), Inches(1.2))
    tb.text_frame.text = "客观结构化指标达标但尚未看图验收"
    prs.save(str(pptx_path))

    pending = score_deck(pptx_path)
    assert pending["deterministic_score"]["score_out_of_30"] > 0
    assert pending["visual_review"]["status"] == "pending_agent_visual_review"
    assert pending["passed_90_bar"] is False
    assert pending["total_score"] is None

    scored = score_deck(
        pptx_path,
        visual_critic_scores={
            "visual_design": 23.0,
            "narrative_quality": 18.0,
            "info_efficiency": 14.0,
            "chart_asset_quality": 9.0,
        },
    )
    assert scored["visual_review"]["status"] == "completed"
    assert scored["total_score"] >= 90.0
    assert scored["passed_90_bar"] is True


def test_unified_issues_json_matches_schema():
    issues_schema = json.loads((ROOT / "schemas" / "issues.schema.json").read_text(encoding="utf-8"))
    payload = build_unified_issues(
        "sdk-demo",
        qa_result={
            "issues": [
                {"slide": 2, "severity": "critical", "category": "text-overflow", "detail": "文本框高度超出安全区"}
            ]
        },
        anti_ai_result={
            "findings": [
                {"slide": 3, "severity": "warning", "rule": "wall-of-text", "detail": "单页纯文本超过 165 字"}
            ]
        },
    )
    jsonschema.validate(instance=payload, schema=issues_schema)
    assert len(payload["issues"]) == 2
    assert payload["issues"][0]["severity"] == "blocking"


def test_inject_native_chart_slots_handles_rows_2d_table(tmp_path: Path):
    pptx_path = tmp_path / "slot_table.pptx"
    prs = Presentation()
    prs.slide_width = Inches(13.3333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    tb = slide.shapes.add_textbox(Inches(1.0), Inches(1.5), Inches(10.0), Inches(4.0))
    tb.text_frame.text = "[[NATIVE_CHART:DS_TBL:table]]"
    prs.save(str(pptx_path))

    svg_dir = tmp_path / "svg"
    svg_dir.mkdir()
    (svg_dir / "slide-01.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720">'
        '<rect id="slot_dataset__DS_TBL__table" x="96" y="144" width="960" height="384" fill="none"/>'
        "</svg>",
        encoding="utf-8",
    )
    datasets_by_id = {
        "DS_TBL": {
            "dataset_id": "DS_TBL",
            "rows": [
                ["方案", "PUE", "单机柜功率"],
                ["风冷", "1.45", "18 kW"],
                ["液冷", "1.12", "65 kW"],
            ],
        }
    }

    injected = inject_native_chart_slots(pptx_path, svg_dir, datasets_by_id, style_name="ikb")
    assert injected == 1
    prs_after = Presentation(str(pptx_path))
    tables = [s for s in prs_after.slides[0].shapes if getattr(s, "has_table", False)]
    assert len(tables) == 1
    assert tables[0].table.rows[1].cells[0].text == "风冷"


def test_political_civic_blocks_ai_generated_asset(tmp_path: Path):
    am_path = tmp_path / "asset_manifest.json"
    am_path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": "civic-demo",
                "assets": [
                    {
                        "asset_id": "IMG1",
                        "source_type": "ai_generated",
                        "output_path": "assets/hero.png",
                        "editability": "raster_asset",
                        "license": {"status": "unknown"},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    res = validate_asset_manifest(am_path, deck_type="political_civic")
    assert res["status"] == "FAIL"
    assert any(i["severity"] == "critical" for i in res["issues"])


def test_sdk_cli_init_catalog_validate_audit(tmp_path: Path):
    py = sys.executable
    cli = str(ROOT / "scripts" / "studio_cli.py")
    proj = tmp_path / "cli_proj"

    subprocess.run([py, cli, "init", "--project", str(proj), "--title", "CLI Test", "--style", "style-b-swiss"], check=True)
    assert (proj / "project_manifest.json").exists()
    assert (proj / "narrative_plan.json").exists()
    assert (proj / "asset_manifest.json").exists()

    cat = subprocess.run([py, cli, "catalog", "--query", "swiss"], capture_output=True, text=True, check=True)
    cat_data = json.loads(cat.stdout)
    assert cat_data["count"] >= 1

    val = subprocess.run([py, cli, "validate", "--project", str(proj)], capture_output=True, text=True, check=True)
    val_data = json.loads(val.stdout)
    assert "issues" in val_data
    assert (proj / "issues.json").exists()

    pptx_path = proj / "demo.pptx"
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.shapes.add_textbox(Inches(1), Inches(1), Inches(8), Inches(1)).text_frame.text = "CLI Audit Slide"
    prs.save(str(pptx_path))

    aud = subprocess.run([py, cli, "audit", "--pptx", str(pptx_path), "--project", str(proj)], capture_output=True, text=True, check=True)
    aud_data = json.loads(aud.stdout)
    assert aud_data["rubric"]["passed_90_bar"] is False
    assert aud_data["rubric"]["visual_review"]["status"] == "pending_agent_visual_review"
