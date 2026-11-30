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


def test_phase3_schemas_validate_artifacts():
    for schema_name, target in [
        ("project_manifest.schema.json", ROOT / "projects" / "ai-datacenter-2026" / "project_manifest.json"),
        ("claim_registry.schema.json", ROOT / "projects" / "ai-datacenter-2026" / "claim_registry.json"),
        ("presentation_ir.schema.json", ROOT / "projects" / "ai-datacenter-2026" / "presentation_ir.json"),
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
    # Copy projects/ai-datacenter-2026 into tmp_path so tests don't mutate repo state
    proj = tmp_path / "ai-datacenter-2026"
    shutil.copytree(ROOT / "projects" / "ai-datacenter-2026", proj)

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
    base_pptx = ROOT / "output" / "02-corporate-strategy" / "industrial-global-strategy.pptx"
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
    proj = tmp_path / "dc_no_com"
    shutil.copytree(ROOT / "projects" / "ai-datacenter-2026", proj)
    res = ProjectOrchestrator(proj).run(quality="fast", no_com=True)
    assert res["execution_log"]["apply_motion"] == "degraded_no_com"
    assert res["nodes"]["render"]["renderer"] == "openxml-preview"
    assert res["gates"]["com_overflow"]["status"] == "not_executed_no_com"
