"""G3 (table vs structure file) and G4 (geometric plausibility), every CIF in by_id.zip.

Per-structure results go to data/derived/cif_results.csv (not committed: derived from CC BY-NC
data). Summaries go into results.json.
"""
from __future__ import annotations

import csv
import io
import math
import warnings
import zipfile
from multiprocessing import Pool
from pathlib import Path

from .. import manifest

TOLERANCES = (0.01, 0.05, 0.1, 0.2)
RHO_FLAG = 0.60
DERIVED = manifest.DATA / "derived"
FIELDS = ["id", "status", "reason", "formula", "nsites", "volume", "density",
          "sg_0.01", "sg_0.05", "sg_0.1", "sg_0.2", "pg_0.01", "pg_0.1",
          "dmin", "dmin_pair", "rho", "rho_pair"]

_zip = None
_radius = None


def _init(zpath: str):
    global _zip, _radius
    warnings.filterwarnings("ignore")
    _zip = zipfile.ZipFile(zpath)
    from pymatgen.analysis.molecule_structure_comparator import CovalentRadius
    _radius = CovalentRadius.radius


def _one(name: str) -> dict:
    from pymatgen.io.cif import CifParser
    from pymatgen.symmetry.analyzer import SpacegroupAnalyzer
    mid = name.rsplit("/", 1)[-1][:-4]
    row = {"id": mid, "status": "ok", "reason": ""}
    try:
        st = CifParser.from_str(_zip.read(name).decode()).parse_structures(primitive=False)[0]
    except Exception as e:  # noqa: BLE001  (any parse failure is reported, never hidden)
        row.update(status="unparseable", reason=f"{type(e).__name__}: {str(e)[:120]}")
        return row
    if not st.is_ordered:
        row.update(status="ok", reason="disordered (partial occupancy)")
    row.update(formula=st.composition.formula.replace(" ", ""), nsites=len(st),
               volume=round(st.volume, 6), density=round(float(st.density), 6))
    for tol in TOLERANCES:
        try:
            sga = SpacegroupAnalyzer(st, symprec=tol)
            row[f"sg_{tol}"] = sga.get_space_group_number()
            if tol in (0.01, 0.1):
                row[f"pg_{tol}"] = sga.get_point_group_symbol()
        except Exception as e:  # noqa: BLE001
            row[f"sg_{tol}"] = -1
            row["reason"] = (row["reason"] + f"; spglib failed at {tol}: {type(e).__name__}").strip("; ")
    # shortest interatomic distance, including an atom and its own periodic image
    import numpy as np
    dm = st.distance_matrix.copy()
    np.fill_diagonal(dm, np.inf)
    best = (math.inf, None, None)
    if len(st) > 1:
        i, j = np.unravel_index(int(np.argmin(dm)), dm.shape)
        best = (float(dm[i, j]), st[int(i)].specie.symbol, st[int(j)].specie.symbol)
    lat = st.lattice.get_niggli_reduced_lattice()
    short_vec = float(min(lat.abc))  # every atom has an image of itself at this distance
    if short_vec < best[0]:
        best = (short_vec, "self", "image")
    d, a, b = best
    row["dmin"] = round(d, 6)
    row["dmin_pair"] = f"{a}-{b}"
    syms = [s.specie.symbol for s in st]
    if all(s in _radius for s in syms):
        r = np.array([_radius[s] for s in syms])
        cands = []
        if len(st) > 1:
            ratio = dm / (r[:, None] + r[None, :])
            k, l = np.unravel_index(int(np.argmin(ratio)), ratio.shape)
            cands.append((float(ratio[k, l]), f"{syms[int(k)]}-{syms[int(l)]}"))
        big = max(range(len(syms)), key=lambda q: r[q])
        cands.append((short_vec / (2 * r[big]), f"{syms[big]}-{syms[big]} (own periodic image)"))
        rho, pair = min(cands)
        row["rho"] = round(rho, 6)
        row["rho_pair"] = pair
    else:
        row["rho"] = ""
        row["rho_pair"] = "element without covalent radius: " + ",".join(sorted({s for s in syms if s not in _radius}))
    return row


def run(limit: int | None = None, workers: int = 4, log=print) -> Path:
    zpath = manifest.path("gnome/by_id.zip")
    with zipfile.ZipFile(zpath) as z:
        names = sorted(n for n in z.namelist() if n.endswith(".CIF"))
    if limit:
        names = names[:limit]
    DERIVED.mkdir(parents=True, exist_ok=True)
    out = DERIVED / ("cif_results.csv" if not limit else f"cif_results_first{limit}.csv")
    log(f"G3/G4: {len(names)} structures, {workers} workers")
    rows = []
    with Pool(workers, initializer=_init, initargs=(str(zpath),)) as pool:
        for k, r in enumerate(pool.imap(_one, names, chunksize=200), 1):
            rows.append(r)
            if k % 50000 == 0:
                log(f"  {k} done")
    rows.sort(key=lambda r: r["id"])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return out


def load(path: Path):
    import pandas as pd
    return pd.read_csv(path, dtype={"id": str}, keep_default_na=False, na_values=[""])
