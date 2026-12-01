"""Thin compatibility CLI wrapper delegating to skills/ppt-studio/scripts/studio_cli.py."""

from __future__ import annotations

from pathlib import Path
import runpy
import sys

_ROOT = Path(__file__).resolve().parent.parent
_SKILL_ROOT = _ROOT / "skills" / "ppt-studio"
_SCRIPTS_DIR = _SKILL_ROOT / "scripts"
for _p in (_SCRIPTS_DIR, _SKILL_ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

if __name__ == "__main__":
    runpy.run_path(str(_SCRIPTS_DIR / "studio_cli.py"), run_name="__main__")
