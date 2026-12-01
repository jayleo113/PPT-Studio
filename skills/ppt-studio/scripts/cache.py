"""Lightweight local asset cache to prevent duplicate image-generation calls and 429 rate limits."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import time

DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent.parent / "assets" / "cache"


def _prompt_key(prompt: str, aspect_ratio: str = "16:9") -> str:
    norm = f"{aspect_ratio.strip()}|{ ' '.join(prompt.strip().lower().split()) }"
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:16]


def lookup_cached_asset(
    prompt: str,
    aspect_ratio: str = "16:9",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path | None:
    """Return cached image path if an exact prompt + aspect_ratio match exists."""
    key = _prompt_key(prompt, aspect_ratio)
    meta_file = cache_dir / f"{key}.json"
    if not meta_file.exists():
        return None
    try:
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        img_path = cache_dir / meta["filename"]
        if img_path.exists() and img_path.stat().st_size > 0:
            return img_path
    except Exception:
        return None
    return None


def store_cached_asset(
    prompt: str,
    source_image: str | Path,
    aspect_ratio: str = "16:9",
    provider: str = "image-generator",
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> Path:
    """Copy a generated/fetched image into local cache with provenance metadata."""
    src = Path(source_image).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Source image not found: {src}")
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = _prompt_key(prompt, aspect_ratio)
    filename = f"{key}{src.suffix.lower() or '.png'}"
    dst = cache_dir / filename
    if src != dst:
        shutil.copy2(src, dst)
    meta = {
        "key": key,
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
        "provider": provider,
        "filename": filename,
        "cached_at": int(time.time()),
    }
    (cache_dir / f"{key}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return dst
