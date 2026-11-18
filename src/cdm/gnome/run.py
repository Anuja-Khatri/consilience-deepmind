"""Module G: GNoME. Runs G1-G6 and writes results/gnome/results.json (see docs/SPEC.md §4)."""
from __future__ import annotations

import csv
from functools import lru_cache

import numpy as np
import pandas as pd
from pymatgen.core import Composition

from .. import manifest
from ..receipts import write_results
from ..verdicts import check
from . import cards, claims, cif, table as T, versions as V

ATTRIBUTION = ("Derived from the GNoME dataset (Merchant et al., Nature 2023; google-deepmind/materials_discovery), "
               "used under CC BY-NC 4.0. Non-commercial use only.")


@lru_cache(maxsize=None)
def _c(f):
    return Composition(f)


def g3_g4(cur: pd.DataFrame, cifres: pd.DataFrame) -> tuple[list, dict, dict]:
    m = cur.merge(cifres, left_on="MaterialId", right_on="id", how="outer", indicator=True)
    out, flags = [], {}
    only_table = m[m["_merge"] == "left_only"]["MaterialId"].tolist()
    only_zip = m[m["_merge"] == "right_only"]["id"].tolist()
    both = m[m["_merge"] == "both"].copy()
    unp = both[both["status"] != "ok"]
    ok = both[both["status"] == "ok"].copy()
    n = len(both)
    unp_list = [{"id": i, "reason": r} for i, r in zip(unp["id"], unp["reason"])]

    comp_bad = [i for i, a, b in zip(ok["id"], ok["formula"], ok["Composition"]) if not _c(a).almost_equals(_c(b))]
    out.append(check("G3-1", "Structure file composition equals the table's Composition", n,
                     [{"id": i} for i in comp_bad], unp_list))
    ns_bad = ok[ok["nsites"].astype(int) != ok["NSites"].astype(int)]
    out.append(check("G3-2", "Number of sites in the structure file equals NSites", n,
                     [{"id": i, "cif": int(a), "table": int(b)} for i, a, b in zip(ns_bad["id"], ns_bad["nsites"], ns_bad["NSites"])]))
    vol_rel = (ok["volume"].astype(float) - ok["Volume"]).abs() / ok["Volume"]
    vb = ok[vol_rel > 1e-3]
    out.append(check("G3-3", "Cell volume in the structure file equals Volume (relative 1e-3)", n,
                     [{"id": i, "cif": float(a), "table": float(b)} for i, a, b in zip(vb["id"], vb["volume"], vb["Volume"])],
                     note=f"largest relative difference {float(vol_rel.max()):.3g}"))
    den_rel = (ok["density"].astype(float) - ok["Density"]).abs() / ok["Density"]
    db = ok[den_rel > 1e-3]
    out.append(check("G3-4", "Density from the structure file equals Density (g/cm3, relative 1e-3)", n,
                     [{"id": i, "cif": float(a), "table": float(b)} for i, a, b in zip(db["id"], db["density"], db["Density"])],
                     note=f"largest relative difference {float(den_rel.max()):.3g}"))
    # space group: smallest preregistered tolerance that reproduces the table's number
    tols = cif.TOLERANCES
    sgn = ok["Space Group Number"].astype(int)
    first = pd.Series(np.nan, index=ok.index)
    for t in reversed(tols):  # smallest reproducing tolerance wins
        col = f"sg_{t}".replace(".", "_")
        first = first.where(ok[col].astype(int) != sgn, t)
    ok = ok.assign(_sg_first=first)
    sg_none = ok[ok["_sg_first"].isna()]
    dist = {str(t): int((ok["_sg_first"] == t).sum()) for t in tols}
    out.append(check("G3-5", "Space Group Number reproduced by spglib at one of the preregistered tolerances "
                     "(0.01, 0.05, 0.1, 0.2)", n,
                     [{"id": i, "table": int(tab), **{f"sg_{t}": int(sg_none.loc[k, f"sg_{t}".replace(".", "_")]) for t in tols}}
                      for k, i, tab in zip(sg_none.index, sg_none["id"], sg_none["Space Group Number"])],
                     note=f"smallest reproducing tolerance: {dist}; the documentation does not state the tolerance used"))
    # point group (explains G2-8): which tolerance gives the table's Point Group?
    pg_tab = ok["Point Group"].astype(str)
    pg_sg = ok["Space Group"].map(lambda s: T._sg(s).point_group if isinstance(s, str) else None)
    mism = ok[pg_tab != pg_sg]
    pg_at = {"0.01": int((mism["Point Group"].astype(str) == mism["pg_0.01"].astype(str)).sum()) if len(mism) else 0,
             "0.1": int((mism["Point Group"].astype(str) == mism["pg_0.1"].astype(str)).sum()) if len(mism) else 0}
    out.append(check("G3-6", "Where Point Group disagrees with Space Group (G2-8): does the structure file reproduce "
                     "the listed Point Group at a tight (0.01) or loose (0.1) tolerance?", len(mism), [],
                     note=f"{len(mism)} rows: the listed Point Group is reproduced at symprec 0.01 in {pg_at['0.01']} "
                          f"and at 0.1 in {pg_at['0.1']} (descriptive)"))
    pg_detail = {"rows": int(len(mism)), "listed_pg_equals_pg_at_0.01": pg_at["0.01"], "listed_pg_equals_pg_at_0.1": pg_at["0.1"]}
    for i in comp_bad:
        flags[i] = "exception(G3-1)"
    for i in ns_bad["id"]:
        flags[i] = "exception(G3-2)"
    for i in vb["id"]:
        flags.setdefault(i, "exception(G3-3)")
    for i in db["id"]:
        flags.setdefault(i, "exception(G3-4)")
    for i in sg_none["id"]:
        flags.setdefault(i, "exception(G3-5)")
    for d in unp_list:
        flags[d["id"]] = "unparseable"
    if only_table or only_zip:
        out.append(check("G3-0", "Every table row has a structure file and vice versa", len(m),
                         [{"id": i, "problem": "no CIF"} for i in only_table] + [{"id": i, "problem": "no table row"} for i in only_zip]))
    # G4
    rho = pd.to_numeric(both["rho"], errors="coerce")
    norad = both[rho.isna() & (both["status"] == "ok")]
    flagged = both[rho < cif.RHO_FLAG].assign(_rho=rho[rho < cif.RHO_FLAG]).sort_values(["_rho", "id"])
    g4 = check("G4-1", f"Shortest interatomic distance at least {cif.RHO_FLAG} of the covalent radii sum "
               "(Cordero 2008), including each atom's own periodic image", int(rho.notna().sum()),
               [{"id": i, "rho": float(q), "pair": p, "dmin": float(d), "dmin_pair": dp}
                for i, q, p, d, dp in zip(flagged["id"], flagged["_rho"], flagged["rho_pair"], flagged["dmin"], flagged["dmin_pair"])],
               [{"id": i, "reason": p} for i, p in zip(norad["id"], norad["rho_pair"])],
               note=f"rho below 0.70: {int((rho < 0.70).sum())}; below 0.80: {int((rho < 0.80).sum())} (descriptive); "
                    f"median rho {float(rho.median()):.3f}")
    out.append(g4)
    geo = {"rho_quantiles": {q: float(rho.quantile(q)) for q in (0.0, 0.001, 0.01, 0.5, 0.99, 1.0)},
           "below_0.6": int((rho < 0.6).sum()), "below_0.7": int((rho < 0.7).sum()), "below_0.8": int((rho < 0.8).sum()),
           "no_radius": int(len(norad))}
    return out, flags, {"point_group_explanation": pg_detail, "geometry": geo, "sg_first_tolerance": dist}


def run(cif_limit: int | None = None, workers: int = 4) -> int:
    needed = [v[0] for v in T.VERSIONS.values()] + ["gnome/stable_materials_r2scan.csv", "gnome/elemental_references.json",
                                                    "gnome/by_id.zip"] + [s[0] for s in claims.SOURCES.values()]
    manifest.verify_present(needed)
    vers, table_checks = {}, {}
    for label in T.VERSIONS:
        res, df = T.checks(label)
        for c in res:
            c["role"] = "finding" if label == T.CURRENT else "history"
            if label != T.CURRENT and c["id"] == "G2-5" and c["n_exceptions"]:
                c["note"] += ("; expected for a release before the 21 Nov 2024 note 'Ensure consistency in formation "
                              "energies, provide used elemental references': these rows are checked against the "
                              "references published then, so differences here are history, not findings")
            if label != T.CURRENT and c["id"] == "G2-11" and c["n_exceptions"]:
                c["note"] += ("; in this release some compositions appear more than once (rows listed share a "
                              "composition with another row); the current release has unique compositions")
        vers[label] = df
        table_checks[label] = res
        print(f"G2 {label}: {len(df):,} rows; " + ", ".join(f"{c['id']}:{c['n_exceptions']}" for c in res))
    r2 = pd.read_csv(manifest.path("gnome/stable_materials_r2scan.csv"))
    cif_path = cif.DERIVED / ("cif_results.csv" if not cif_limit else f"cif_results_first{cif_limit}.csv")
    if not cif_path.exists():
        cif.run(limit=cif_limit, workers=workers)
    cifres = cif.load(cif_path)
    for col in ("sg_0.01", "sg_0.05", "sg_0.1", "sg_0.2"):
        cifres[col.replace(".", "_")] = pd.to_numeric(cifres[col], errors="coerce").fillna(-1).astype(int)
    cur = vers[T.CURRENT]
    if cif_limit:
        cur = cur[cur["MaterialId"].isin(set(cifres["id"]))]
    g34, flags, extra = g3_g4(cur, cifres)
    ctx = claims.Ctx(vers, cifres if not cif_limit else None, r2)
    g1 = claims.run(ctx)
    g6 = V.diff(vers)
    _, card_counts = cards.build(vers, r2, cifres if not cif_limit else None, flags)

    # flagged IDs (exceptions only) for the committed results
    rows = []
    for label, res in table_checks.items():
        for c in res:
            for e in c["exceptions"]:
                rows.append({"release": label, "check": c["id"], "id": e["id"], "detail": {k: v for k, v in e.items() if k != "id"}})
    for c in g34:
        for e in c["exceptions"]:
            rows.append({"release": T.CURRENT, "check": c["id"], "id": e["id"], "detail": {k: v for k, v in e.items() if k != "id"}})
    flagged_path = manifest.RESULTS / "gnome" / "flagged_ids.csv"
    flagged_path.parent.mkdir(parents=True, exist_ok=True)
    with open(flagged_path, "w", newline="", encoding="utf-8") as f:
        f.write(f"# {ATTRIBUTION}\n")
        w = csv.DictWriter(f, fieldnames=["release", "check", "id", "detail"])
        w.writeheader()
        for r in sorted(rows, key=lambda r: (r["release"], r["check"], r["id"])):
            w.writerow(r)

    inputs = {k: v.get("sha256") for k, v in manifest.load().get("files", {}).items() if k.startswith(("gnome/", "docs/gnome"))}
    results = {"module": "gnome", "attribution": ATTRIBUTION, "inputs": inputs, "cif_limit": cif_limit,
               "claims": g1, "table_checks": table_checks, "structure_checks": g34, "structure_extra": extra,
               "versions": g6, "claim_cards": card_counts}
    digest = write_results(manifest.RESULTS / "gnome" / "results.json", results)
    print(f"gnome: {len(g1)} claims; results hash {digest[:16]}")
    for c in g1:
        print(f"  {c['id']}: {c['verdict']}" + (f" ({c.get('condition')})" if c.get("condition") else ""))
    for c in g34:
        print(f"  {c['id']}: {c['verdict']} n={c['n_checked']} exc={c['n_exceptions']} unp={c['n_unparseable']}")
    return 0
