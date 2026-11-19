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
ALAB = "https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-023-06734-w/MediaObjects/"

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
    # AlphaEvolve paper source (Georgiev, Gómez-Serrano, Tao, Wagner), versions 3 (evidence) and 1 (for review)
    "docs/alphaevolve_paper_v3_src.tgz": ("url", "https://arxiv.org/e-print/2511.02864v3"),
    "docs/alphaevolve_paper_v1_src.tgz": ("url", "https://arxiv.org/e-print/2511.02864v1"),
    # A-Lab (Szymanski et al., Nature 624, 86 (2023), CC BY 4.0), the updated supplementary files and the 2026 correction
    "alab/esm_si.pdf": ("url", ALAB + "41586_2023_6734_MOESM1_ESM.pdf"),
    "alab/supplementary_data.zip": ("url", ALAB + "41586_2023_6734_MOESM3_ESM.zip"),
    "alab/article.html": ("url", "https://www.nature.com/articles/s41586-023-06734-w"),
    "alab/correction.html": ("url", "https://www.nature.com/articles/s41586-025-09992-y"),
}

# Git repositories, pinned by commit (anonymous reads of public repositories).
GIT_INPUTS = {
    "formal-conjectures": "https://github.com/google-deepmind/formal-conjectures",
    "erdosproblems": "https://github.com/teorth/erdosproblems",
    "alphaevolve-problems": "https://github.com/google-deepmind/alphaevolve_repository_of_problems",
    "alphaevolve-results": "https://github.com/google-deepmind/alphaevolve_results",
}

# S3 prefixes (anonymous HTTPS reads of the Materials Project open data, CC BY 4.0), pinned by a tree hash:
# the SHA-256 of the sorted "key sha256" lines of every object under the prefix.
MP_BUCKET = "https://materialsproject-build.s3.amazonaws.com/"
S3_INPUTS = {
    "mp/2022-10-28/summary": "collections/2022-10-28/summary/",
    "mp/2022-10-28/provenance": "collections/2022-10-28/provenance/",
    # creation dates only: the 2022 provenance collection covers 78,694 of 158,435 materials
    "mp/2025-09-25/provenance": "collections/2025-09-25/provenance/",
}

# Web pages change for reasons unrelated to the claims (scripts, layout), so their hashes are
# recorded but a change only produces a warning; claims are re-read from the text each run.
SOFT = {"docs/gnome_blog.html", "alab/article.html", "alab/correction.html"}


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


def _s3_list(prefix: str) -> list:
    import re
    keys, tok = [], None
    while True:
        q = {"list-type": "2", "prefix": prefix}
        if tok:
            q["continuation-token"] = tok
        r = requests.get(MP_BUCKET, params=q, timeout=120)
        r.raise_for_status()
        keys += [(k, int(sz)) for k, sz in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>", r.text)]
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", r.text)
        if not m:
            return sorted(keys)
        tok = m.group(1)


def fetch_s3(name: str, prefix: str, log=print) -> dict:
    """Download every object under prefix into data/<name>/ (skipping files already there with the right size)."""
    from concurrent.futures import ThreadPoolExecutor
    dest = path(name)
    objs = _s3_list(prefix)

    def get(item):
        key, size = item
        out = dest / key[len(prefix):]
        if not (out.exists() and out.stat().st_size == size):
            _download(MP_BUCKET + key, out)
        return key[len(prefix):], sha256_file(out)

    with ThreadPoolExecutor(8) as ex:
        hashes = sorted(ex.map(get, objs))
    (dest.parent / (dest.name + ".index.txt")).write_text("".join(f"{k} {h}\n" for k, h in hashes), encoding="utf-8")
    tree = hashlib.sha256("".join(f"{k} {h}\n" for k, h in hashes).encode()).hexdigest()
    log(f"{name}: {len(hashes)} objects, tree hash {tree[:16]}")
    return {"url": MP_BUCKET + prefix, "objects": len(hashes), "tree_sha256": tree,
            "bytes": sum(s for _, s in objs)}


def load() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def fetch(only: str | None = None, refresh: bool = False, log=print) -> int:
    """Download what is missing and verify everything. Returns the number of hard mismatches."""
    manifest = load()
    entries = dict(manifest.get("files", {}))
    bad = 0
    for name, (kind, src) in INPUTS.items():
        if only and not name.startswith(only) and not (only == "gnome" and name.startswith("docs/gnome")) \
                and not (only == "imobench" and name.startswith("docs/imobench")) \
                and not (only == "alphaevolve" and name.startswith("docs/alphaevolve")):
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
    for name, prefix in S3_INPUTS.items():
        if only not in (None, "mp"):
            continue
        rec = fetch_s3(name, prefix, log)
        old = entries.get(name)
        if old and old.get("tree_sha256") != rec["tree_sha256"] and not refresh:
            log(f"ERROR {name}: tree hash differs from the manifest")
            bad += 1
            continue
        if refresh or not old:
            rec["retrieved"] = dt.date.today().isoformat()
            entries[name] = rec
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
