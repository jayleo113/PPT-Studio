"""Thin compatibility wrapper re-exporting SSOT from skills/ppt-studio/scripts/validators/narrative_validator.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[1]
_SKILL_ROOT = _ROOT / "skills" / "ppt-studio"
_SCRIPTS_DIR = _SKILL_ROOT / "scripts"
for _p in (_SCRIPTS_DIR, _SKILL_ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

_TARGET = _SKILL_ROOT / "scripts/validators/narrative_validator.py"
_SPEC = importlib.util.spec_from_file_location("ssot_validators_narrative_validator", _TARGET)
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)
globals().update({k: v for k, v in vars(_MOD).items() if not k.startswith("__")})
