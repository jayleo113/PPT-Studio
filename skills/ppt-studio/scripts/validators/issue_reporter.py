"""Normalize all PPT-Studio validators and COM checks into schemas/issues.schema.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _map_severity(raw: str) -> str:
    low = (raw or "").strip().lower()
    if low in {"critical", "high", "blocking", "error", "fail"}:
        return "blocking"
    if low in {"warning", "medium", "warn"}:
        return "warning"
    return "info"


def build_unified_issues(
    project_id: str,
    *,
    qa_result: dict[str, Any] | None = None,
    anti_ai_result: dict[str, Any] | None = None,
    narrative_result: dict[str, Any] | None = None,
    evidence_result: dict[str, Any] | None = None,
    com_overflow_result: dict[str, Any] | None = None,
    extra_issues: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Aggregate validator outputs into a schema-compliant issues.json document."""
    items: list[dict[str, Any]] = []
    seq = 1

    def _next_id(prefix: str) -> str:
        nonlocal seq
        iid = f"{prefix}-{seq:03d}"
        seq += 1
        return iid

    if qa_result:
        for iss in qa_result.get("issues", []):
            items.append(
                {
                    "issue_id": _next_id("QA"),
                    "severity": _map_severity(iss.get("severity", "warning")),
                    "slide_id": str(iss.get("slide", "deck")),
                    "element_id": iss.get("shape"),
                    "category": iss.get("category", "qa"),
                    "observation": iss.get("detail", ""),
                    "expected": "Zero structural QA defects or overflow.",
                    "owner": "studio_compiler",
                    "invalidate": ["compile_pptx", "render_slides"],
                    "recheck": ["audit"],
                }
            )

    if anti_ai_result:
        for f in anti_ai_result.get("findings", []):
            items.append(
                {
                    "issue_id": _next_id("ANTIAI"),
                    "severity": _map_severity(f.get("severity", "medium")),
                    "slide_id": str(f.get("slide", "deck")),
                    "element_id": None,
                    "category": f.get("rule", "anti-ai"),
                    "observation": f.get("detail", ""),
                    "expected": f.get("suggestion", "Follow anti-AI aesthetic & copy guidelines."),
                    "owner": "external_agent",
                    "invalidate": ["narrative_plan", "svg_slides", "compile_pptx"],
                    "recheck": ["audit"],
                }
            )

    if narrative_result:
        for iss in narrative_result.get("issues", []):
            items.append(
                {
                    "issue_id": _next_id("NARR"),
                    "severity": _map_severity(iss.get("severity", "warning")),
                    "slide_id": str(iss.get("slide", "deck")),
                    "element_id": None,
                    "category": iss.get("rule", "narrative"),
                    "observation": iss.get("detail", ""),
                    "expected": "Pass narrative_plan anti-AI and pacing checks.",
                    "owner": "external_agent",
                    "invalidate": ["narrative_plan", "svg_slides"],
                    "recheck": ["validate"],
                }
            )

    if evidence_result:
        for iss in evidence_result.get("issues", []):
            items.append(
                {
                    "issue_id": _next_id("EVID"),
                    "severity": _map_severity(iss.get("severity", "warning")),
                    "slide_id": str(iss.get("slide", "deck")),
                    "element_id": iss.get("entity_id") or iss.get("claim_id"),
                    "category": iss.get("rule", "evidence"),
                    "observation": iss.get("detail", ""),
                    "expected": "Claims, entity constraints, and slide copy must match.",
                    "owner": "external_agent",
                    "invalidate": ["claim_registry", "entity_registry", "svg_slides"],
                    "recheck": ["validate"],
                }
            )

    if com_overflow_result:
        for iss in com_overflow_result.get("issues", []):
            items.append(
                {
                    "issue_id": _next_id("COM"),
                    "severity": _map_severity(iss.get("severity", "blocking")),
                    "slide_id": str(iss.get("slide", "deck")),
                    "element_id": iss.get("shape"),
                    "category": iss.get("category", "com-text-overflow"),
                    "observation": iss.get("detail", str(iss)),
                    "expected": "BoundHeight must fit within slide frame without clipping.",
                    "owner": "external_agent",
                    "invalidate": ["svg_slides", "compile_pptx", "render_slides"],
                    "recheck": ["render", "audit"],
                }
            )

    for iss in extra_issues or []:
        row = dict(iss)
        row.setdefault("issue_id", _next_id("SDK"))
        row["severity"] = _map_severity(row.get("severity", "warning"))
        row.setdefault("slide_id", "deck")
        row.setdefault("element_id", None)
        row.setdefault("expected", "Satisfy SDK contract.")
        row.setdefault("owner", "external_agent")
        row.setdefault("invalidate", [])
        items.append(row)

    return {
        "schema_version": "1.0",
        "project_id": project_id,
        "issues": items,
    }


def write_unified_issues(out_path: str | Path, payload: dict[str, Any]) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path
