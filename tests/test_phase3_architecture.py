"""Phase 3 Architecture End-to-End & Regression Test Suite."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import jsonschema
from pptx import Presentation

from engine.orchestration.orchestrator import ProjectOrchestrator, probe_capabilities
from engine.pptx.template_adapter import adapt_from_template, revise_single_slide
from resources.catalog.registry import resource_search
from validators.evidence_validator import validate_evidence


ROOT = Path(__file__).resolve().parent.parent


def _make_self_contained_project(proj: Path) -> Path:
    """Create a minimal, schema-valid self-contained project in tmp_path (no .gitignore deps)."""
    proj.mkdir(parents=True, exist_ok=True)
    (proj / "project_manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": proj.name,
                "title": "Self-Contained SDK Test Deck",
                "mode": "autonomous",
                "quality_tier": "standard",
                "audience": "Engineering",
                "scenario": "technical-briefing",
                "language": "zh-CN",
                "slide_range": [2, 4],
                "aspect_ratio": "16:9",
                "allow_web_research": False,
                "design_system_id": "corporate-strategy",
                "motion_mode": "restrained",
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (proj / "claim_registry.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": proj.name,
                "claims": [
                    {
                        "claim_id": "C1",
                        "text": "2026年算力密度提升至 2.4x",
                        "status": "verified",
                        "evidence_ids": ["E1"],
                        "dataset_id": "DS1",
                        "used_in_slides": ["S2"],
                    }
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (proj / "entity_registry.json").write_text(
        json.dumps({"schema_version": "1.0", "project_id": proj.name, "entities": []}, indent=2),
        encoding="utf-8",
    )
    (proj / "dataset_registry.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": proj.name,
                "datasets": [
                    {
                        "dataset_id": "DS_NATIVE",
                        "title": "Native Chart Capex",
                        "chart_type": "bar",
                        "labels": ["2024", "2025", "2026", "2027"],
                        "series": [{"name": "Capex", "values": [60, 110, 170, 230]}],
                        "source": "Internal Benchmark",
                    },
                    {
                        "dataset_id": "DS1",
                        "title": "Compute Density Trend",
                        "chart_type": "line",
                        "labels": ["2024", "2025", "2026", "2027"],
                        "series": [{"name": "Density", "values": [1.0, 1.4, 1.8, 2.4]}],
                        "source": "Internal Benchmark",
                    },
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (proj / "asset_requests.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "requests": [
                    {
                        "asset_id": "A_TREND",
                        "generator": "trend_panel",
                        "dataset_id": "DS1",
                        "filename": "trend_panel.png",
                        "query": "trend_panel",
                        "editability": "raster_asset",
                    }
                ],
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (proj / "presentation_ir.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "project_id": proj.name,
                "title": "Self-Contained SDK Test Deck",
                "design_system_id": "corporate-strategy",
                "slides": [
                    {
                        "slide_id": "S1",
                        "narrative_role": "cover",
                        "question_answered": "What is this deck about?",
                        "elements": [
                            {
                                "id": "s1_title",
                                "type": "text",
                                "text": "Self-Contained SDK Test Deck",
                                "box": [1.0, 2.0, 10.0, 1.5],
                                "editability": "native",
                            }
                        ],
                    },
                    {
                        "slide_id": "S2",
                        "narrative_role": "evidence",
                        "question_answered": "How does density scale?",
                        "claim_ids": ["C1"],
                        "dataset_ids": ["DS_NATIVE"],
                        "elements": [
                            {
                                "id": "s2_title",
                                "type": "text",
                                "text": "Compute Density Trend",
                                "box": [0.8, 0.5, 11.0, 0.8],
                                "editability": "native",
                            },
                            {
                                "id": "s2_chart",
                                "type": "chart",
                                "chartType": "line",
                                "box": [0.8, 1.6, 11.0, 4.5],
                                "editability": "native",
                                "dataset_id": "DS_NATIVE",
                            },
                        ],
                    },
                ],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return proj


def test_phase3_schemas_validate_artifacts(tmp_path: Path):
    proj = _make_self_contained_project(tmp_path / "schema_proj")
    for schema_name, target in [
        ("project_manifest.schema.json", proj / "project_manifest.json"),
        ("claim_registry.schema.json", proj / "claim_registry.json"),
        ("presentation_ir.schema.json", proj / "presentation_ir.json"),
        ("entity_registry.schema.json", ROOT / "examples" / "03-apple-keynote-launch" / "entity_registry.json"),
    ]:
        schema = json.loads((ROOT / "schemas" / schema_name).read_text(encoding="utf-8"))
        data = json.loads(target.read_text(encoding="utf-8"))
        jsonschema.validate(instance=data, schema=schema)


def test_resource_catalog_search_hits():
    hits = resource_search("trend datacenter", filters={"kind": "diagram_generator"})
    assert len(hits) >= 1
    assert hits[0]["resource_id"] == "RES_GEN_TREND_PANEL"


def test_full_dag_incremental_invalidation_and_motion(tmp_path: Path):
    proj = _make_self_contained_project(tmp_path / "ai-datacenter-2026")

    orch = ProjectOrchestrator(proj)
    res1 = orch.run(quality="standard", no_com=False)

    pptx_path = proj / "output" / "ai-datacenter-2026.pptx"
    assert pptx_path.exists()
    assert (proj / "output" / "shape_map.json").exists()
    assert (proj / "output" / "previews" / "contact_sheet.png").exists()
    assert res1["gates"]["evidence"]["status"] == "PASS"
    assert res1["gates"]["qa"]["status"] == "PASS"
    assert res1["gates"]["contrast"]["status"] == "PASS"

    # Verify COM Motion applied if COM is available
    caps = probe_capabilities()
    if caps["powerpoint_com"]["available"]:
        assert res1["nodes"]["apply_motion"]["status"] == "ok"
        assert res1["gates"]["com_overflow"]["status"] == "PASS"

    # Incremental Invalidation Proof: mutate DS_DC_CAPEX (used by S02 native chart, NOT AS_POWER_TREND)
    dr_path = proj / "dataset_registry.json"
    dr = json.loads(dr_path.read_text(encoding="utf-8"))
    dr["datasets"][0]["series"][0]["values"] = [72, 128, 195, 260]
    dr_path.write_text(json.dumps(dr, ensure_ascii=False, indent=2), encoding="utf-8")

    res2 = orch.run(quality="standard", no_com=False)
    assert "rebuilt=0, cache_hits=1" in res2["execution_log"]["assets"]
    assert res2["execution_log"]["compile_pptx"] == "rebuilt"


def test_template_adaptation_and_single_slide_revision(tmp_path: Path):
    from pptx import Presentation

    base_pptx = tmp_path / "base_template.pptx"
    prs = Presentation()
    for idx in range(2):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        tx = slide.shapes.add_textbox(100000, 100000, 4000000, 1000000)
        tx.text_frame.text = f"Slide {idx + 1}"
    prs.save(str(base_pptx))
    adapted = tmp_path / "adapted.pptx"
    adapt_res = adapt_from_template(
        base_pptx,
        [{"title": "Adapted Slide 1", "body": "Preserves master & theme"}, {"title": "Adapted Slide 2", "body": "Second slide"}],
        adapted,
    )
    assert adapted.exists()
    assert adapt_res["slide_count"] == 2

    # Single-slide targeted revision on ai-datacenter-2026 output or smoke pptx
    proj_pptx = ROOT / "projects" / "ai-datacenter-2026" / "output" / "ai-datacenter-2026.pptx"
    if proj_pptx.exists():
        rev_out = tmp_path / "revised.pptx"
        rev = revise_single_slide(proj_pptx, 2, {"S02_TITLE": "Revised Slide 2 Title"}, rev_out)
        assert rev["untouched_slides_preserved"] is True
        assert "S02_TITLE" in rev["updated_shapes"]


def test_baseline_regressions_fixed():
    # 1. AURA entity consistency (140mm fan < 168mm chassis, no 180mm fan)
    aura_ent = json.loads((ROOT / "examples" / "03-apple-keynote-launch" / "entity_registry.json").read_text(encoding="utf-8"))
    aura_ev = validate_evidence({}, aura_ent, {}, ROOT / "examples" / "03-apple-keynote-launch" / "deck_spec.json")
    assert aura_ev["status"] == "PASS"
    aura_spec_text = (ROOT / "examples" / "03-apple-keynote-launch" / "deck_spec.json").read_text(encoding="utf-8")
    assert "180mm" not in aura_spec_text

    # 2. FlashSparse simulation claim wording check
    fs_claims = json.loads((ROOT / "examples" / "01-scientific-research" / "claim_registry.json").read_text(encoding="utf-8"))
    fs_ev = validate_evidence(fs_claims, {}, {}, ROOT / "examples" / "01-scientific-research" / "deck_spec.json")
    assert fs_ev["status"] == "PASS"


def test_degraded_no_com_mode_honest_reporting(tmp_path: Path):
    proj = _make_self_contained_project(tmp_path / "dc_no_com")
    res = ProjectOrchestrator(proj).run(quality="fast", no_com=True)
    assert res["execution_log"]["apply_motion"] == "degraded_no_com"
    assert res["nodes"]["render"]["renderer"] == "openxml-preview"
    assert res["gates"]["com_overflow"]["status"] == "not_executed_no_com"
