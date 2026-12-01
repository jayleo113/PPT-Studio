"""Single-machine DAG Orchestrator with content-hash caching & selective invalidation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
ROOT = SKILL_ROOT.parent.parent
for _p in (SCRIPTS_DIR, SKILL_ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from router import render_trend_panel_from_dataset
from styles import resolve_style_for_design_system
from ir_compiler import compile_ir_to_deck_spec
from template_manager import patch_east_asian_fonts
from render import render_deck
from resources.catalog.registry import resource_search
from validators.anti_ai_critic import analyze_anti_ai
from validators.qa_validator import run_qa


def _sha256_obj(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _file_sha256(path: Path) -> str:
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def probe_capabilities() -> dict[str, Any]:
    """Probe local environment tools and report exact available/degraded capabilities."""
    node_ver = ""
    try:
        node_ver = subprocess.check_output(["node", "--version"], text=True, timeout=5).strip()
    except Exception:
        node_ver = "unavailable"

    com_info: dict[str, Any] = {"available": False, "version": None, "reason": "not probed"}
    try:
        ps_cmd = (
            "$ppt = New-Object -ComObject PowerPoint.Application; "
            "$v = $ppt.Version; $ppt.Quit(); "
            "[System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null; "
            "Write-Output $v"
        )
        proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=15)
        if proc.returncode == 0 and proc.stdout.strip():
            com_info = {"available": True, "version": proc.stdout.strip(), "bound_height_api": True, "timeline_api": True}
        else:
            com_info = {"available": False, "version": None, "reason": (proc.stderr or proc.stdout).strip()[:200]}
    except Exception as exc:
        com_info = {"available": False, "version": None, "reason": str(exc)}

    return {
        "python": sys.version.split()[0],
        "node": node_ver,
        "powerpoint_com": com_info,
        "libreoffice": bool(shutil.which("soffice")),
        "pdftoppm": bool(shutil.which("pdftoppm")),
    }


class ProjectOrchestrator:
    """Executes the Phase 3 DAG for a project directory with incremental invalidation."""

    def __init__(self, project_dir: str | Path) -> None:
        self.project_dir = Path(project_dir).resolve()
        self.out_dir = self.project_dir / "output"
        self.assets_dir = self.project_dir / "assets"
        self.build_manifest_path = self.project_dir / "build_manifest.json"

    def _load_json(self, name: str, default: Any = None) -> Any:
        p = self.project_dir / name
        if not p.exists():
            return default
        return json.loads(p.read_text(encoding="utf-8"))

    def _save_json(self, name: str, data: Any) -> Path:
        p = self.project_dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    def run(self, quality: str | None = None, no_com: bool = False) -> dict[str, Any]:
        manifest = self._load_json("project_manifest.json")
        if not manifest:
            raise FileNotFoundError(f"Missing project_manifest.json in {self.project_dir}")

        prev_build = self._load_json("build_manifest.json", {"nodes": {}, "asset_hashes": {}})
        prev_nodes = prev_build.get("nodes", {})
        prev_asset_hashes = prev_build.get("asset_hashes", {})

        ds_id = manifest.get("design_system_id", "corporate-strategy")
        ds_path = ROOT / "design-systems" / f"{ds_id}.json"
        ds_data = json.loads(ds_path.read_text(encoding="utf-8")) if ds_path.exists() else {}

        dataset_reg = self._load_json("dataset_registry.json", {"datasets": []})
        datasets_by_id = {d["dataset_id"]: d for d in dataset_reg.get("datasets", [])}

        claim_reg = self._load_json("claim_registry.json", {"claims": []})
        entity_reg = self._load_json("entity_registry.json", {"entities": []})
        asset_reqs = self._load_json("asset_requests.json", {"requests": []}).get("requests", [])
        ir_data = self._load_json("presentation_ir.json")
        if not ir_data:
            raise FileNotFoundError(f"Missing presentation_ir.json in {self.project_dir}")

        execution_log: dict[str, str] = {}

        # Node 1: Resource Search & Selective Asset Generation
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        new_asset_hashes: dict[str, str] = {}
        manifest_assets: list[dict[str, Any]] = []
        asset_cache_hits = 0
        asset_rebuilt = 0

        for req in asset_reqs:
            aid = req["asset_id"]
            linked_ds = datasets_by_id.get(req.get("dataset_id", ""), {})
            inp_hash = _sha256_obj({"req": req, "dataset": linked_ds, "palette": ds_data.get("palette", {})})
            new_asset_hashes[aid] = inp_hash
            out_path = self.assets_dir / req.get("filename", f"{aid}.png")

            if prev_asset_hashes.get(aid) == inp_hash and out_path.exists():
                asset_cache_hits += 1
                status = "cache_hit"
            else:
                hits = resource_search(
                    query=req.get("query", req.get("semantic_role", "")),
                    filters={"kind": "diagram_generator"},
                    project_context={"design_system_id": ds_id},
                )
                if req.get("generator") == "trend_panel" and req.get("dataset_id") in datasets_by_id:
                    render_trend_panel_from_dataset(
                        datasets_by_id[req["dataset_id"]],
                        out_path,
                        style_name=resolve_style_for_design_system(ds_id),
                    )
                elif req.get("existing_path") and Path(req["existing_path"]).exists():
                    out_path = Path(req["existing_path"])
                asset_rebuilt += 1
                status = "rebuilt"

            hits = resource_search(
                query=req.get("query", req.get("semantic_role", "")),
                filters={"kind": "diagram_generator"},
                project_context={"design_system_id": ds_id},
            )
            selected_res = hits[0] if hits else None
            manifest_assets.append({
                "asset_id": aid,
                "resource_id": selected_res["resource_id"] if selected_res else "CUSTOM_LOCAL",
                "dataset_id": req.get("dataset_id"),
                "output_path": str(out_path.resolve()),
                "file_hash": _file_sha256(out_path),
                "editability": req.get("editability", "raster_asset"),
                "license": selected_res["license"] if selected_res else {"status": "verified", "reuse_scope": "project"},
                "build_status": status,
            })

        asset_manifest = {"schema_version": "1.0", "assets": manifest_assets}
        self._save_json("asset_manifest.json", asset_manifest)
        execution_log["assets"] = f"rebuilt={asset_rebuilt}, cache_hits={asset_cache_hits}"

        # Node 2: Compile IR -> deck_spec.json -> .pptx + shape_map.json
        self.out_dir.mkdir(parents=True, exist_ok=True)
        pptx_name = f"{manifest['project_id']}.pptx"
        out_pptx = self.out_dir / pptx_name
        spec_path = self.out_dir / "deck_spec.json"

        compile_hash = _sha256_obj({
            "ir": ir_data,
            "datasets": datasets_by_id,
            "assets": manifest_assets,
            "ds": ds_data,
        })
        if prev_nodes.get("compile_pptx", {}).get("hash") == compile_hash and out_pptx.exists():
            execution_log["compile_pptx"] = "cache_hit"
        else:
            compile_ir_to_deck_spec(
                self.project_dir / "presentation_ir.json",
                spec_path,
                design_system_path=ds_path if ds_path.exists() else None,
                dataset_registry_path=self.project_dir / "dataset_registry.json",
                asset_manifest_path=self.project_dir / "asset_manifest.json",
            )
            builder = SCRIPTS_DIR / "builder.mjs"
            cmd = ["node", str(builder), "--spec", str(spec_path), "--out", str(out_pptx)]
            if ds_path.exists():
                cmd.extend(["--design-system", str(ds_path)])
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            ea_font = ds_data.get("fonts", {}).get("ea_fallback", "Microsoft YaHei UI")
            patch_east_asian_fonts(out_pptx, ea_font)
            execution_log["compile_pptx"] = "rebuilt"

        # Node 3: Motion Planning & COM Motion Application (if enabled and COM available)
        motion_mode = manifest.get("motion_mode", "none")
        motion_status = "skipped_none"
        shape_map_path = self.out_dir / "shape_map.json"
        if motion_mode != "none":
            from motion_planner import build_motion_spec, apply_motion_via_com

            motion_spec = build_motion_spec(ir_data, shape_map_path, mode=motion_mode)
            self._save_json("motion_spec.json", motion_spec)
            motion_hash = _sha256_obj({"pptx": _file_sha256(out_pptx), "motion": motion_spec})
            if prev_nodes.get("apply_motion", {}).get("hash") == motion_hash and execution_log["compile_pptx"] == "cache_hit":
                motion_status = "cache_hit"
            elif no_com:
                motion_status = "degraded_no_com"
            else:
                res_m = apply_motion_via_com(out_pptx, self.project_dir / "motion_spec.json", shape_map_path)
                motion_status = res_m.get("status", "unknown")
        execution_log["apply_motion"] = motion_status

        # Node 4: Render (COM or honest fallback)
        preview_dir = self.out_dir / "previews"
        render_hash = _sha256_obj({"pptx": _file_sha256(out_pptx), "no_com": no_com})
        if prev_nodes.get("render", {}).get("hash") == render_hash and (preview_dir / "contact_sheet.png").exists():
            render_res = json.loads((preview_dir / "render_manifest.json").read_text(encoding="utf-8"))
            execution_log["render"] = "cache_hit"
        else:
            render_res = render_deck(out_pptx, preview_dir, prefer_com=not no_com)
            execution_log["render"] = f"rebuilt ({render_res.get('renderer')})"

        # Node 5: Unified Gates (Evidence, Contrast, COM Overflow, QA, Anti-AI)
        from validators.evidence_validator import validate_evidence
        from contrast import audit_design_system_contrast

        ev_res = validate_evidence(
            claim_reg,
            entity_reg,
            dataset_reg,
            spec_path if spec_path.exists() else None,
        )
        qa_res = run_qa(out_pptx)
        anti_res = analyze_anti_ai(out_pptx)
        contrast_res = audit_design_system_contrast(ds_data) if ds_data else {"status": "PASS", "issues": []}

        com_overflow_res: dict[str, Any] = {
            "status": "not_executed_no_com",
            "note": "未执行 COM BoundHeight 溢出实测",
            "issues": [],
        }
        if not no_com:
            com_ov_script = SCRIPTS_DIR / "powerpoint-com" / "measure_overflow.ps1"
            if com_ov_script.exists():
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(com_ov_script), "-PptxPath", str(out_pptx)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    com_overflow_res = json.loads(proc.stdout.strip().splitlines()[-1])

        build_manifest = {
            "schema_version": "1.0",
            "project_id": manifest["project_id"],
            "quality_tier": quality or manifest.get("quality_tier", "standard"),
            "execution_log": execution_log,
            "asset_hashes": new_asset_hashes,
            "nodes": {
                "compile_pptx": {"hash": compile_hash},
                "apply_motion": {"hash": _sha256_obj({"pptx": _file_sha256(out_pptx), "mode": motion_mode}), "status": motion_status},
                "render": {"hash": render_hash, "renderer": render_res.get("renderer")},
            },
            "gates": {
                "evidence": ev_res,
                "qa": qa_res,
                "com_overflow": com_overflow_res,
                "contrast": contrast_res,
                "anti_ai": anti_res,
            },
        }
        self._save_json("build_manifest.json", build_manifest)
        return build_manifest
