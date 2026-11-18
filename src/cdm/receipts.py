"""Canonical JSON and hashes. Results are hashed without timestamps, so two runs on the
same inputs give the same hash."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


def _clean(x):
    if isinstance(x, float):
        if math.isnan(x):
            return None
        return float(f"{x:.6g}")  # summaries keep 6 significant figures
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in sorted(x.items(), key=lambda kv: str(kv[0]))}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if hasattr(x, "item") and not isinstance(x, (str, bytes)):  # numpy scalars
        return _clean(x.item())
    return x


def canonical_json(obj) -> str:
    return json.dumps(_clean(obj), sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def write_results(path: Path, results: dict) -> str:
    """Write results JSON (pretty, canonical values) and return the hash of the canonical form."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = json.loads(canonical_json(results))
    digest = sha256_text(canonical_json(clean))
    path.write_text(json.dumps(clean, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return digest
