"""Searchable Resource Catalog Registry (Phase 3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


CATALOG_PATH = Path(__file__).resolve().parent / "index.json"


def _load_catalog() -> dict[str, Any]:
    if not CATALOG_PATH.exists():
        return {"schema_version": "1.0", "resources": []}
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _save_catalog(data: dict[str, Any]) -> None:
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def resource_register(record: dict[str, Any]) -> dict[str, Any]:
    """Register or update a resource record in resources/catalog/index.json."""
    required = ("resource_id", "kind", "version", "title", "license")
    for field in required:
        if field not in record:
            raise ValueError(f"Resource record missing required field '{field}'")

    cat = _load_catalog()
    resources = [r for r in cat["resources"] if not (r["resource_id"] == record["resource_id"] and r["version"] == record["version"])]
    resources.append(record)
    cat["resources"] = resources
    _save_catalog(cat)
    return record


def resource_get(resource_id: str, version: str | None = None) -> dict[str, Any] | None:
    """Retrieve a resource by ID (and optional version)."""
    cat = _load_catalog()
    matches = [r for r in cat["resources"] if r["resource_id"] == resource_id]
    if not matches:
        return None
    if version:
        for m in matches:
            if m.get("version") == version:
                return m
        return None
    return sorted(matches, key=lambda x: x.get("version", "0.0.0"), reverse=True)[0]


def resource_search(
    query: str = "",
    filters: dict[str, Any] | None = None,
    project_context: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Search resources by keyword, domain, semantic_role, kind, editability, and verified license."""
    cat = _load_catalog()
    filters = filters or {}
    q_terms = [t.strip().lower() for t in query.split() if t.strip()]

    results: list[tuple[int, dict[str, Any]]] = []
    for r in cat["resources"]:
        # License & validation filter
        lic_status = r.get("license", {}).get("status", "unknown")
        if filters.get("require_verified_license", True) and lic_status not in ("verified", "analytical_reference"):
            continue
        if filters.get("kind") and r.get("kind") != filters["kind"]:
            continue
        if filters.get("domain") and filters["domain"] not in r.get("domains", []):
            continue
        if filters.get("semantic_role") and filters["semantic_role"] not in r.get("semantic_roles", []):
            continue
        if filters.get("editability") and r.get("editability") != filters["editability"]:
            continue

        haystack = " ".join([
            r.get("resource_id", ""),
            r.get("title", ""),
            " ".join(r.get("domains", [])),
            " ".join(r.get("semantic_roles", [])),
            " ".join(r.get("style_affinity", [])),
        ]).lower()

        score = 0
        if q_terms:
            hits = sum(1 for t in q_terms if t in haystack)
            if hits == 0:
                continue
            score += hits * 10
        else:
            score += 5

        if project_context:
            ds = project_context.get("design_system_id")
            if ds and ds in r.get("style_affinity", []):
                score += 5
        if r.get("validation", {}).get("status") == "tested":
            score += 3
        results.append((score, r))

    results.sort(key=lambda x: x[0], reverse=True)
    return [r for _, r in results]
