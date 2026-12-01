"""Core unit and integration tests for PPT-Studio."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess

import jsonschema

from engine.layout.grid import GridSpec, check_text_overflow
from engine.pptx.template_manager import audit_editability, inspect_template
from validators.anti_ai_critic import analyze_anti_ai
from validators.qa_validator import run_qa
from validators.rubric_scorer import score_deck


ROOT = Path(__file__).resolve().parent.parent


def test_all_design_systems_valid_against_schema():
    schema = json.loads((ROOT / "design-systems" / "schema.json").read_text(encoding="utf-8"))
    ds_files = [p for p in (ROOT / "design-systems").glob("*.json") if p.name != "schema.json"]
    assert len(ds_files) >= 10
    for p in ds_files:
        data = json.loads(p.read_text(encoding="utf-8"))
        jsonschema.validate(instance=data, schema=schema)


def test_grid_and_overflow_estimation():
    grid = GridSpec()
    box = grid.box(1, 6, 2, 4)
    assert box["x"] > 0 and box["w"] > 5.0
    overflow_short, _ = check_text_overflow("简短结论：性能提升 24%", 5.0, 1.0, 14)
    assert not overflow_short
    overflow_long, _ = check_text_overflow("这是一段非常长的测试文本。" * 30, 3.0, 0.5, 16)
    assert overflow_long


def test_end_to_end_smoke_build_render_qa(tmp_path: Path):
    spec = {
        "meta": {"title": "Smoke Test Deck", "author": "PPT-Studio"},
        "slides": [
            {
                "background": "background",
                "elements": [
                    {"type": "text", "x": 0.65, "y": 1.2, "w": 11.0, "h": 1.2, "text": "Smoke Test Cover — 中文排版测试", "fontRole": "heading", "fontSize": 34, "bold": True, "color": "text_primary"},
                    {"type": "line", "x": 0.65, "y": 2.5, "w": 4.0, "h": 0, "color": "accent", "width": 2.5},
                ],
            },
            {
                "background": "background",
                "elements": [
                    {"type": "text", "x": 0.65, "y": 0.55, "w": 11.5, "h": 0.7, "text": "Native Chart & Table Verification", "fontRole": "heading", "fontSize": 22, "bold": True, "color": "text_primary"},
                    {
                        "type": "chart",
                        "chartType": "bar",
                        "x": 0.65,
                        "y": 1.5,
                        "w": 6.0,
                        "h": 4.5,
                        "labels": ["Q1", "Q2", "Q3", "Q4"],
                        "series": [{"name": "Revenue", "values": [12, 18, 25, 31]}],
                    },
                    {
                        "type": "table",
                        "x": 7.0,
                        "y": 1.5,
                        "w": 5.5,
                        "rows": [["Metric", "Value"], ["Latency", "14 ms"], ["Throughput", "9.2k/s"]],
                    },
                ],
            },
        ],
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    ds_path = ROOT / "design-systems" / "scientific-editorial.json"
    out_dir = tmp_path / "out"

    proc = subprocess.run(
        [
            str(ROOT / ".venv" / "Scripts" / "python.exe"),
            str(ROOT / "scripts" / "studio_cli.py"),
            "pipeline",
            "--spec",
            str(spec_path),
            "--design-system",
            str(ds_path),
            "--out-dir",
            str(out_dir),
            "--name",
            "smoke",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    pptx_path = out_dir / "smoke.pptx"
    assert pptx_path.exists()
    assert (out_dir / "previews" / "slide-01.png").exists()
    assert (out_dir / "previews" / "slide-02.png").exists()
    assert (out_dir / "previews" / "contact_sheet.png").exists()

    edit = audit_editability(pptx_path)
    assert edit["native_charts"] == 1
    assert edit["native_tables"] == 1
    assert edit["native_text_boxes"] >= 2

    qa = run_qa(pptx_path)
    assert qa["status"] == "PASS"

    anti = analyze_anti_ai(pptx_path)
    assert anti["anti_ai_score_out_of_15"] >= 13.0

    pending_score = score_deck(pptx_path)
    assert pending_score["passed_90_bar"] is False
    assert pending_score["visual_review"]["status"] == "pending_agent_visual_review"

    score = score_deck(
        pptx_path,
        visual_critic_scores={
            "visual_design": 23.0,
            "narrative_quality": 18.0,
            "info_efficiency": 14.0,
            "chart_asset_quality": 9.0,
        },
    )
    assert score["passed_90_bar"] is True
    assert inspect_template(pptx_path)["slide_count"] == 2
