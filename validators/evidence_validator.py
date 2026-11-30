"""Evidence, Claim, Entity, and Dataset consistency validator (Phase 3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def validate_evidence(
    claim_registry: dict[str, Any],
    entity_registry: dict[str, Any],
    dataset_registry: dict[str, Any],
    deck_spec_path: Path | None = None,
    source_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    known_sources = {s.get("source_id") for s in (source_manifest or {}).get("sources", [])}

    deck_text = ""
    if deck_spec_path and deck_spec_path.exists():
        spec = json.loads(deck_spec_path.read_text(encoding="utf-8"))
        parts: list[str] = []
        for s in spec.get("slides", []):
            for el in s.get("elements", []):
                if el.get("type") == "text":
                    parts.append(el.get("text", ""))
        deck_text = "\n".join(parts)

    # 1. Check prohibited implications for simulated/estimate/hypothetical claims
    for cl in claim_registry.get("claims", []):
        prohibited = cl.get("prohibited_implications", [])
        for p_phrase in prohibited:
            if p_phrase and p_phrase in deck_text:
                issues.append({
                    "severity": "blocking",
                    "category": "claim_wording_violation",
                    "claim_id": cl["claim_id"],
                    "detail": f"Prohibited implication '{p_phrase}' found in deck text for {cl['status']} claim.",
                })

    # 2. Check entity physical constraints
    for ent in entity_registry.get("entities", []):
        specs = ent.get("specs", {})
        w_mm = specs.get("width_mm")
        fan_mm = specs.get("fan_diameter_mm")
        if isinstance(w_mm, (int, float)) and isinstance(fan_mm, (int, float)) and fan_mm >= w_mm:
            issues.append({
                "severity": "blocking",
                "category": "entity_physical_conflict",
                "entity_id": ent["entity_id"],
                "detail": f"fan_diameter_mm ({fan_mm}) >= chassis width_mm ({w_mm}).",
            })

    # 3. Check waterfall / sum consistency in datasets
    for ds in dataset_registry.get("datasets", []):
        if ds.get("kind") == "waterfall" and "expected_end" in ds:
            calc = ds.get("start", 0) + sum(ds.get("positive", [])) - sum(ds.get("negative", []))
            if abs(calc - ds["expected_end"]) > 1e-3:
                issues.append({
                    "severity": "blocking",
                    "category": "dataset_sum_mismatch",
                    "dataset_id": ds["dataset_id"],
                    "detail": f"Waterfall sum {calc} != expected_end {ds['expected_end']}.",
                })

    blocking = [i for i in issues if i["severity"] == "blocking"]
    return {
        "status": "PASS" if not blocking else "FAIL",
        "blocking_count": len(blocking),
        "issues": issues,
    }
