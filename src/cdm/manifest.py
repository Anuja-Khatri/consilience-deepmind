"""Inputs: where each file comes from, and the pinned hashes it must have.

`cdm fetch` downloads every input into data/ (never committed) and checks it against
inputs/MANIFEST.json. With --refresh it records new hashes instead.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

import requests

from .receipts import sha256_file

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("CDM_DATA", ROOT / "data"))
MANIFEST = ROOT / "inputs" / "MANIFEST.json"
RESULTS = Path(os.environ.get("CDM_RESULTS", ROOT / "results"))

GCS = "https://storage.googleapis.com/gdm_materials_discovery/"
GCS_META = "https://storage.googleapis.com/storage/v1/b/gdm_materials_discovery/o/"
RAW_SUPERHUMAN = "https://raw.githubusercontent.com/google-deepmind/superhuman/main/imobench/"
RAW_GNOME = "https://raw.githubusercontent.com/google-deepmind/materials_discovery/main/"
BLOG = "https://deepmind.google/blog/millions-of-new-materials-discovered-with-deep-learning/"

# name -> (kind, source)
INPUTS = {
    # GNoME, current release (9 Dec 2024)
    "gnome/stable_materials_summary.csv": ("gcs", "gnome_data/stable_materials_summary.csv"),
    "gnome/stable_materials_r2scan.csv": ("gcs", "gnome_data/stable_materials_r2scan.csv"),
    "gnome/elemental_references.json": ("gcs", "gnome_data/elemental_references.json"),
    "gnome/by_id.zip": ("gcs", "gnome_data/by_id.zip"),
    "gnome/external_materials_summary.csv": ("gcs", "external_data/external_materials_summary.csv"),
    "gnome/mp_snapshot_summary.csv": ("gcs", "external_data/mp_snapshot_summary.csv"),
    # GNoME, legacy releases
    "gnome/legacy/2023-11-29_summary.csv": ("gcs", "gnome_data/legacy_versions/11_29/11_29_stable_materials_summary.csv"),
    "gnome/legacy/2023-12-01_summary.csv": ("gcs", "gnome_data/legacy_versions/12_1_23/stable_materials_summary.csv"),
    "gnome/legacy/2024-08-21_summary.csv": ("gcs", "gnome_data/legacy_versions/8_21_24/stable_materials_summary.csv"),
    # GNoME documentation (claims are read from these)
    "docs/gnome_README.md": ("url", RAW_GNOME + "README.md"),
    "docs/gnome_DATASET.md": ("url", RAW_GNOME + "DATASET.md"),
    "docs/gnome_blog.html": ("url", BLOG),
    # IMO Bench
    "imobench/answerbench_v2.csv": ("url", RAW_SUPERHUMAN + "answerbench_v2.csv"),
    "imobench/answerbench.csv": ("url", RAW_SUPERHUMAN + "answerbench.csv"),
    "imobench/proofbench_v2.csv": ("url", RAW_SUPERHUMAN + "proofbench_v2.csv"),
    "imobench/proofbench.csv": ("url", RAW_SUPERHUMAN + "proofbench.csv"),
    "imobench/gradingbench.csv": ("url", RAW_SUPERHUMAN + "gradingbench.csv"),
    "imobench/lean_proof_bench_v2.csv": ("url", RAW_SUPERHUMAN + "lean_proof_bench_v2.csv"),
    "imobench/lean_proof_bench.csv": ("url", RAW_SUPERHUMAN + "lean_proof_bench.csv"),
    "docs/imobench_README.md": ("url", RAW_SUPERHUMAN + "README.md"),
}

# Git repositories, pinned by commit (anonymous reads of public repositories).
GIT_INPUTS = {
    "formal-conjectures": "https://github.com/google-deepmind/formal-conjectures",
    "erdosproblems": "https://github.com/teorth/erdosproblems",
    "alphaevolve-problems": "https://github.com/google-deepmind/alphaevolve_repository_of_problems",
}

# Web pages change for reasons unrelated to the claims (scripts, layout), so their hashes are
# recorded but a change only produces a warning; claims are re-read from the text each run.
SOFT = {"docs/gnome_blog.html"}


def path(name: str) -> Path:
    return DATA / name


def _gcs_meta(obj: str) -> dict:
    r = requests.get(GCS_META + requests.utils.quote(obj, safe=""),
                     params={"fields": "generation,md5Hash,size,updated"}, timeout=60)
    r.raise_for_status()
    return r.json()


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.replace(dest)


def _md5_b64(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return base64.b64encode(h.digest()).decode()


def load() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def fetch(only: str | None = None, refresh: bool = False, log=print) -> int:
    """Download what is missing and verify everything. Returns the number of hard mismatches."""
    manifest = load()
    entries = dict(manifest.get("files", {}))
    bad = 0
    for name, (kind, src) in INPUTS.items():
        if only and not name.startswith(only) and not (only == "gnome" and name.startswith("docs/gnome")) \
                and not (only == "imobench" and name.startswith("docs/imobench")):
            continue
        dest = path(name)
        meta = {}
        if kind == "gcs":
            meta = _gcs_meta(src)
            url = GCS + src
        else:
            url = src
        if not dest.exists():
            log(f"downloading {name}")
            _download(url, dest)
        digest = sha256_file(dest)
        rec = {"url": url, "sha256": digest, "size": dest.stat().st_size}
        if kind == "gcs":
            rec.update(gcs_generation=meta.get("generation"), gcs_md5=meta.get("md5Hash"),
                       gcs_updated=meta.get("updated"))
            if meta.get("md5Hash") and _md5_b64(dest) != meta["md5Hash"]:
                log(f"ERROR {name}: downloaded file does not match the bucket's md5")
                bad += 1
        old = entries.get(name)
        if old and old.get("sha256") != digest and not refresh:
            if name in SOFT:
                log(f"note {name}: page changed since the manifest (claims are re-read from text)")
            else:
                log(f"ERROR {name}: sha256 differs from inputs/MANIFEST.json "
                    f"({old.get('sha256')[:12]} vs {digest[:12]}); rerun with --refresh to accept")
                bad += 1
                continue
        if refresh or not old:
            rec["retrieved"] = dt.date.today().isoformat()
            entries[name] = rec
    import subprocess
    for name, url in GIT_INPUTS.items():
        if only and only not in ("git", name):
            continue
        dest = path(name)
        if not dest.exists():
            log(f"cloning {name}")
            subprocess.run(["git", "clone", "-q", "--filter=blob:none", url, str(dest)], check=True,
                           env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"})
        old = entries.get(name, {})
        if old.get("commit") and not refresh:
            subprocess.run(["git", "-C", str(dest), "checkout", "-q", old["commit"]], check=True)
        head = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
        if old.get("commit") and old["commit"] != head and not refresh:
            log(f"ERROR {name}: checkout is at {head[:12]}, manifest pins {old['commit'][:12]}")
            bad += 1
            continue
        if refresh or not old:
            entries[name] = {"url": url, "commit": head, "retrieved": dt.date.today().isoformat()}
    if refresh or entries != manifest.get("files"):
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps({"note": "Pinned inputs. data/ itself is never committed "
                                                "(GNoME data is CC BY-NC 4.0; IMO Bench is CC-BY 4.0).",
                                        "files": dict(sorted(entries.items()))}, indent=2) + "\n",
                            encoding="utf-8")
    return bad


def verify_present(names) -> None:
    missing = [n for n in names if not path(n).exists()]
    if missing:
        raise SystemExit(f"missing inputs (run `cdm fetch`): {missing}")
