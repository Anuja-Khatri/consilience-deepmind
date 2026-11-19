"""`cdm gate <folder>`: the materials claim gate on any folder of CIFs (any generator), before a claim is made.

For each structure, the gate reports:

- the same structure known in MP 2022-10-28, with the dating tier (PREREGISTRATION addendum v2.3);
- the nearest MP structure type of another composition (prototype screen);
- the local novelty distance;
- duplicates inside the folder;
- bond geometry, and elements with no stable isotope.

Run `python -m cdm.materials.reference mp` and `... dates` first. Output: `<out>/gate_cards.csv` and
`<out>/gate_summary.json`.
"""
from __future__ import annotations

import csv
import json
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np

from ..receipts import sha256_file, write_results
from .amd import amd_and_bonds
from .run import (PROTO_TAU, SNAPSHOT_DATE, LinfIndex, _mp_structures, groups, load_mp, match_many,
                  normalised)


def _read(path: Path):
    warnings.filterwarnings("ignore")
    from pymatgen.core import Structure
    s = Structure.from_file(str(path))
    a, bonds = amd_and_bonds(s)
    radio = sorted({el.symbol for el in s.composition.elements if el.Z >= 84 or el.symbol in ("Tc", "Pm")})
    return s, a, bonds, radio


def run_gate(folder: str, out: str | None = None, workers: int = 4, log=print) -> int:
    folder = Path(folder)
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in (".cif", ".vasp", ".json") or p.name == "POSCAR")
    if not files:
        raise SystemExit(f"no structure files in {folder}")
    out = Path(out or folder / "gate_out")
    out.mkdir(parents=True, exist_ok=True)
    ref, MA = load_mp()
    mp_index = LinfIndex(MA)
    MN = normalised(MA, ref["nsites"].astype(float), ref["volume"].astype(float))
    proto_index = LinfIndex(MN)
    by_formula = defaultdict(list)
    for i, f in enumerate(ref["formula"]):
        by_formula[f].append(i)
    rows, amds, structs = [], [], []
    for p in files:
        try:
            s, a, bonds, radio = _read(p)
        except Exception as e:  # noqa: BLE001 (reported, never hidden)
            rows.append({"file": p.name, "status": f"unparseable: {type(e).__name__}"})
            continue
        structs.append((p.name, s))
        amds.append(a)
        f = s.composition.reduced_formula
        (j, d), = mp_index.nearest(a, 1)
        an = a / (s.volume / len(s)) ** (1 / 3)
        excl = set(by_formula.get(f, ()))
        (j2, d2), = proto_index.nearest(an, 1, exclude=excl)
        rows.append({"file": p.name, "status": "ok", "sha256": sha256_file(p), "formula": f, "nsites": len(s),
                     "local_novelty_distance": round(d, 6), "nearest_mp": ref.at[j, "material_id"],
                     "prototype_candidate": ref.at[j2, "material_id"] if d2 <= PROTO_TAU else "",
                     "prototype_normalised_amd": round(d2, 6), "radioactive": ";".join(radio), **bonds})
    # same structure known: same formula, AMD within 0.1 Å, StructureMatcher
    ok_rows = [r for r in rows if r["status"] == "ok"]
    cand = [(k, mi) for k, (r, a) in enumerate(zip(ok_rows, amds)) for mi in by_formula.get(r["formula"], ())
            if float(np.max(np.abs(a - MA[mi]))) <= 0.1]
    mp_s = _mp_structures(sorted({ref.at[mi, "material_id"] for _, mi in cand}))
    res = match_many([(structs[k][1].as_dict(), mp_s[ref.at[mi, "material_id"]].as_dict(), "species")
                      for k, mi in cand], workers) if cand else []
    for (k, mi), m in zip(cand, res):
        if not m:
            continue
        r = ok_rows[k]
        snap = str(ref.at[mi, "in_gnome_snapshot"]) == "True"
        created = ref.at[mi, "created_at"]
        tier = 1 if snap else 2 if created and created < SNAPSHOT_DATE else 3 if ref.at[mi, "icsd"] else 4
        if not r.get("same_structure_known") or tier < r["tier"]:
            r.update(same_structure_known=ref.at[mi, "material_id"], tier=tier, mp_created_at=created,
                     mp_icsd=ref.at[mi, "icsd"], verdict="mismatch(novelty)" if tier <= 3 else
                     "not_comparable(no creation date before the snapshot)")
    for r in ok_rows:
        r.setdefault("verdict", "prototype known (AMD screen)" if r["prototype_candidate"] else "novel by these tests")
    # duplicates inside the folder (AMD L∞ ≤ 0.01 Å candidates, confirmed with StructureMatcher)
    dup = {}
    if len(amds) > 1:
        idx = LinfIndex(np.vstack(amds))
        P = idx.pairs_within(0.01)
        conf = match_many([(structs[a][1].as_dict(), structs[b][1].as_dict(), "species") for a, b in P], workers)
        okp = [p for p, c in zip(P, conf) if c]
        dup = {"candidate_pairs_0.01": int(len(P)), "confirmed_same_structure": len(okp), **groups(len(amds), okp)}
    keys = sorted({k for r in rows for k in r})
    with open(out / "gate_cards.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    summary = {"folder": str(folder), "structures": len(rows), "unparseable": sum(r["status"] != "ok" for r in rows),
               "verdicts": {v: sum(1 for r in ok_rows if r["verdict"] == v) for v in sorted({r["verdict"] for r in ok_rows})},
               "duplicates_within_folder": dup,
               "reference": "Materials Project 2022-10-28 (CC BY 4.0), dating tiers as in PREREGISTRATION addendum v2.3",
               "limits": "MP's ICSD links miss disordered and solid-solution reports; 'novel by these tests' is not "
                         "'new to science' (LIMITATIONS.md)."}
    digest = write_results(out / "gate_summary.json", summary)
    log(json.dumps(summary, indent=1))
    log(f"cards: {out / 'gate_cards.csv'}; summary hash {digest[:16]}")
    return 0
