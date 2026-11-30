"""Narrative-driven Motion Planner & PowerPoint COM TimeLine applicator."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
from typing import Any


APPLY_MOTION_PS1 = Path(__file__).resolve().parent.parent / "powerpoint-com" / "apply_motion.ps1"


def build_motion_spec(
    ir_data: dict[str, Any],
    shape_map_path: str | Path,
    mode: str = "restrained",
) -> dict[str, Any]:
    shape_map = json.loads(Path(shape_map_path).read_text(encoding="utf-8")).get("shapes", {})
    slides_motion: list[dict[str, Any]] = []

    if mode == "none":
        return {"schema_version": "1.0", "mode": "none", "slides": []}

    for idx, s in enumerate(ir_data.get("slides", []), start=1):
        steps: list[dict[str, Any]] = []
        els = s.get("elements", [])
        # Animate non-title primary visuals/callouts in narrative order
        for el in els:
            eid = el["id"]
            role = el.get("role", "")
            if eid not in shape_map:
                continue
            if role in ("headline", "background", "divider"):
                continue
            effect = "fade" if el.get("type") in ("image", "diagram", "chart", "table") else "appear"
            trigger = "on_click" if (mode in ("teaching_reveal", "keynote") and len(steps) < 3) else "with_previous"
            steps.append({
                "target": eid,
                "shape_name": shape_map[eid]["shape_name"],
                "effect": effect,
                "trigger": trigger,
                "duration_s": 0.35 if effect == "fade" else 0.15,
            })
            if mode == "restrained" and len(steps) >= 2:
                break
        if steps:
            slides_motion.append({
                "slide_index": idx,
                "slide_id": s["slide_id"],
                "steps": steps,
            })

    return {
        "schema_version": "1.0",
        "mode": mode,
        "slides": slides_motion,
        "static_readable_fallback": True,
    }


def apply_motion_via_com(
    pptx_path: str | Path,
    motion_spec_path: str | Path,
    shape_map_path: str | Path,
) -> dict[str, Any]:
    if not APPLY_MOTION_PS1.exists():
        return {"status": "unsupported", "reason": "apply_motion.ps1 missing"}
    proc = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(APPLY_MOTION_PS1),
            "-PptxPath",
            str(Path(pptx_path).resolve()),
            "-MotionSpecPath",
            str(Path(motion_spec_path).resolve()),
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )
    if proc.returncode == 0 and proc.stdout.strip():
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        data["slideshow_capture"] = "not_executed_headless"
        return data
    return {
        "status": "failed",
        "error": (proc.stderr or proc.stdout).strip()[:300],
        "slideshow_capture": "not_executed_headless",
    }
