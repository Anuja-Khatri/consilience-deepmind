"""Build the AMD tables for the Materials Project reference (2022-10-28) and the GNoME release.

Outputs (data/derived/materials/, never committed):
  mp_ref.csv.gz        one row per MP entry: id, reduced formula, nsites, volume, theoretical, ICSD IDs, created_at,
                       formation energy, energy above hull, deprecated
  mp_amd.npy           AMD (k=100), float64, rows in the order of mp_ref.csv.gz
  mp_structures.jsonl.gz  id and pymatgen structure dict (for StructureMatcher on candidate pairs)
  gnome_ids.csv.gz     GNoME MaterialId, reduced formula, nsites, volume (from the CIF in by_id.zip)
  gnome_amd.npy        AMD (k=100) in the order of gnome_ids.csv.gz
"""
from __future__ import annotations

import csv
import glob
import gzip
import io
import json
import time
import warnings
import zipfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from .. import manifest
from .amd import amd, amd_and_bonds

OUT = manifest.DATA / "derived" / "materials"
MP_DIR = "mp/2022-10-28"
BOND_FIELDS = ["bonds", "min_ratio", "mean_abs_dev", "max_abs_dev", "frac_dev_gt_0.30", "bond_note"]


def _date(v):
    if isinstance(v, dict):
        v = v.get("$date")
    return str(v)[:10] if v else ""


def _mp_records():
    prov = {}
    for f in sorted(glob.glob(str(manifest.path(MP_DIR) / "provenance" / "*" / "*.jsonl.gz"))):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                prov[r["material_id"]] = _date(r.get("created_at"))
    for f in sorted(glob.glob(str(manifest.path(MP_DIR) / "summary" / "*" / "*.jsonl.gz"))):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                ids = r.get("database_IDs") or {}
                icsd = ids.get("icsd") or []
                yield {"material_id": r["material_id"],
                       "formula": (r.get("composition_reduced") and _reduced(r)) or r.get("formula_pretty"),
                       "nsites": r.get("nsites"), "volume": r.get("volume"),
                       "theoretical": r.get("theoretical"), "icsd": ";".join(str(x) for x in icsd),
                       "created_at": prov.get(r["material_id"], ""),
                       "formation_energy_per_atom": r.get("formation_energy_per_atom"),
                       "energy_above_hull": r.get("energy_above_hull"), "deprecated": r.get("deprecated")}, \
                    r["structure"]


def _reduced(r):
    from pymatgen.core import Composition
    return Composition(r["composition_reduced"]).reduced_formula


def _amd_of_dict(d):
    warnings.filterwarnings("ignore")
    from pymatgen.core import Structure
    try:
        return amd(Structure.from_dict(d)), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}: {e}"


def build_mp(workers: int = 4, log=print) -> int:
    """Streams the summary files (in sorted file order) so that no more than one chunk is held in memory."""
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rows, amds = [], []
    sfh = gzip.open(OUT / "mp_structures.jsonl.gz", "wt", encoding="utf-8")

    def gen():
        for row, st in _mp_records():
            rows.append(row)
            sfh.write(json.dumps({"id": row["material_id"], "structure": st}) + "\n")
            yield st

    with Pool(workers) as pool:
        for k, (a, err) in enumerate(pool.imap(_amd_of_dict, gen(), chunksize=100)):
            amds.append(a if a is not None else np.full(100, np.nan))
            rows[k]["amd_error"] = err or ""
            if k % 20000 == 0:
                log(f"MP: {k} entries, {time.time() - t0:.0f}s")
    sfh.close()
    np.save(OUT / "mp_amd.npy", np.vstack(amds))
    with gzip.open(OUT / "mp_ref.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    log(f"MP: {len(rows)} entries in {time.time() - t0:.0f}s; {sum(1 for r in rows if r['amd_error'])} AMD failures")
    return 0


def _amd_of_cif(args):
    name, text = args
    warnings.filterwarnings("ignore")
    from pymatgen.core import Structure
    try:
        s = Structure.from_str(text, fmt="cif")
        a, bonds = amd_and_bonds(s)
        radio = sorted({el.symbol for el in s.composition.elements if el.Z >= 84 or el.symbol in ("Tc", "Pm")})
        return name, s.composition.reduced_formula, len(s), s.volume, a, None, bonds, ";".join(radio)
    except Exception as e:  # noqa: BLE001
        return name, "", 0, 0.0, None, f"{type(e).__name__}: {e}", {}, ""


def _cif_iter(zpath: Path):
    with zipfile.ZipFile(zpath) as z:
        names = sorted(n for n in z.namelist() if n.upper().endswith(".CIF"))
        for n in names:
            yield n, z.read(n).decode("utf-8", errors="replace")


def build_gnome(workers: int = 4, log=print) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    ids, amds = [], []
    with Pool(workers) as pool:
        for k, (name, formula, n, vol, a, err, bonds, radio) in enumerate(
                pool.imap(_amd_of_cif, _cif_iter(manifest.path("gnome/by_id.zip")), chunksize=500)):
            mid = Path(name).stem
            row = {"material_id": mid, "formula": formula, "nsites": n, "volume": vol, "amd_error": err or "",
                   "radioactive": radio}
            for f in BOND_FIELDS:
                row[f] = bonds.get(f, "")
            ids.append(row)
            amds.append(a if a is not None else np.full(100, np.nan))
            if k % 50000 == 0:
                log(f"GNoME: {k} CIFs, {time.time() - t0:.0f}s")
    np.save(OUT / "gnome_amd.npy", np.vstack(amds))
    with gzip.open(OUT / "gnome_ids.csv.gz", "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ids[0]))
        w.writeheader()
        w.writerows(ids)
    log(f"GNoME: {len(ids)} CIFs in {time.time() - t0:.0f}s; {sum(1 for r in ids if r['amd_error'])} failures")
    return 0


def add_dates(log=print) -> int:
    """Adds dating evidence to mp_ref.csv.gz (addendum v2.3): created_at_2022, created_at_2025 (kept only when it is
    before the 2022-10-28 build), in_gnome_snapshot (listed in GNoME's external_data/mp_snapshot_summary.csv)."""
    import pandas as pd
    ref = pd.read_csv(OUT / "mp_ref.csv.gz", keep_default_na=False, dtype=str)
    d25 = {}
    for f in sorted(glob.glob(str(manifest.path("mp/2025-09-25/provenance") / "*" / "*.jsonl.gz"))):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                d25[r["material_id"]] = _date(r.get("created_at"))
    snap = set(pd.read_csv(manifest.path("gnome/mp_snapshot_summary.csv"), usecols=["MaterialId"])["MaterialId"])
    ref = ref.rename(columns={"created_at": "created_at_2022"}) if "created_at" in ref else ref
    ref["created_at_2025"] = [d25.get(m, "") if d25.get(m, "") and d25.get(m, "") < "2022-10-28" else ""
                              for m in ref["material_id"]]
    ref["created_at"] = [a or b for a, b in zip(ref["created_at_2022"], ref["created_at_2025"])]
    ref["in_gnome_snapshot"] = ref["material_id"].isin(snap)
    ref.to_csv(OUT / "mp_ref.csv.gz", index=False, compression="gzip")
    log(f"dates: {int((ref['created_at'] != '').sum())} of {len(ref)} dated; {int(ref['in_gnome_snapshot'].sum())} in "
        f"GNoME's snapshot file")
    return 0


if __name__ == "__main__":
    import sys
    which = sys.argv[1]
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    sys.exit(build_mp(w) if which == "mp" else add_dates() if which == "dates" else build_gnome(w))
