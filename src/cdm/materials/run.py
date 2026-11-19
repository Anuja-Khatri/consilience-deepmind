"""Module M1 v2: the materials claim gate (novelty, duplicates, Kurlin's conditions, energy comparability, A-Lab).

See docs/SPEC_V2.md (M1 v2) and PREREGISTRATION.md (v2 and addendum v2.2). Run `python -m cdm.materials.reference mp`
and `... gnome` first; they write the AMD tables to data/derived/materials/.
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import random
import re
import time
import warnings
import zipfile
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from .. import manifest
from ..receipts import write_results
from ..verdicts import check, claim
from .reference import OUT

SNAPSHOT_DATE = "2021-03-31"   # GNoME: "all candidates ... derived from snapshots of databases made in March 2021"
DELTAS = (0.001, 0.01, 0.05, 0.1)
PROJ = [0, 4, 19, 49, 99]      # AMD coordinates used for the k-d tree lower bound
PROTO_TAU = 0.01               # density-normalised AMD threshold for the prototype screen (addendum v2.2)
BLOG = "https://deepmind.google/blog/millions-of-new-materials-discovered-with-deep-learning/"


# ------------------------------------------------------------------ loading
def load_mp():
    ref = pd.read_csv(OUT / "mp_ref.csv.gz", dtype={"icsd": str, "created_at": str}, keep_default_na=False)
    A = np.load(OUT / "mp_amd.npy")
    return ref, A


def load_gnome():
    ids = pd.read_csv(OUT / "gnome_ids.csv.gz", keep_default_na=False, low_memory=False)
    A = np.load(OUT / "gnome_amd.npy")
    return ids, A


def normalised(A, nsites, volume):
    scale = (np.asarray(volume, float) / np.asarray(nsites, float)) ** (1 / 3)
    return A / scale[:, None]


# ------------------------------------------------------------------ exact nearest neighbour in L-infinity
class LinfIndex:
    """Exact L-infinity nearest neighbours: a k-d tree on a few coordinates gives a lower bound, refined on the
    full vectors."""

    def __init__(self, A):
        self.A = A
        self.tree = cKDTree(A[:, PROJ])

    def nearest(self, x, k=1, exclude=None):
        """Return [(index, distance)] of the k nearest (exact), skipping indices in `exclude`."""
        kk = min(len(self.A), 16 + k + (len(exclude) if exclude else 0))
        _, idx = self.tree.query(x[PROJ], k=kk, p=np.inf)
        idx = [i for i in np.atleast_1d(idx) if i < len(self.A) and (not exclude or i not in exclude)]
        d = np.max(np.abs(self.A[idx] - x), axis=1)
        bound = np.sort(d)[min(k, len(d)) - 1]
        cand = self.tree.query_ball_point(x[PROJ], r=bound + 1e-12, p=np.inf)
        if exclude:
            cand = [i for i in cand if i not in exclude]
        d = np.max(np.abs(self.A[cand] - x), axis=1)
        order = np.argsort(d, kind="stable")[:k]
        return [(int(cand[i]), float(d[i])) for i in order]

    def pairs_within(self, delta):
        """All pairs (i < j) with L-infinity distance <= delta."""
        P = self.tree.query_pairs(r=delta, p=np.inf, output_type="ndarray")
        if len(P) == 0:
            return P
        keep = np.empty(len(P), bool)
        for s in range(0, len(P), 2_000_000):
            blk = P[s:s + 2_000_000]
            keep[s:s + 2_000_000] = np.max(np.abs(self.A[blk[:, 0]] - self.A[blk[:, 1]]), axis=1) <= delta
        return P[keep]


def groups(n, pairs):
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in pairs:
        ra, rb = find(int(a)), find(int(b))
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    comp = defaultdict(list)
    for i in {int(x) for p in pairs for x in p}:
        comp[find(i)].append(i)
    sizes = [len(v) for v in comp.values()]
    return {"groups_size_ge2": len(sizes), "entries_in_groups": sum(sizes),
            "excess": sum(sizes) - len(sizes), "largest_group": max(sizes) if sizes else 1}


# ------------------------------------------------------------------ structures and matching
_ZIP = None
_MP_STRUCT = None


def _gnome_structure(mid):
    global _ZIP
    from pymatgen.core import Structure
    if _ZIP is None:
        _ZIP = zipfile.ZipFile(manifest.path("gnome/by_id.zip"))
    return Structure.from_str(_ZIP.read(f"by_id/{mid}.CIF").decode(), fmt="cif")


def _mp_structures(ids):
    from pymatgen.core import Structure
    want, out = set(ids), {}
    with gzip.open(OUT / "mp_structures.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            if not want:
                break
            i = line.find('"id": "') + 7
            mid = line[i:line.find('"', i)]
            if mid in want:
                out[mid] = Structure.from_dict(json.loads(line)["structure"])
                want.discard(mid)
    return out


def _load(x):
    from pymatgen.core import Structure
    return _gnome_structure(x) if isinstance(x, str) else Structure.from_dict(x)


def _match(args):
    """(a, b, kind) -> bool | None. a, b: a GNoME MaterialId (read from by_id.zip in the worker) or a structure
    dict. kind: 'species' (default comparator) or 'framework' (species ignored)."""
    warnings.filterwarnings("ignore")
    from pymatgen.analysis.structure_matcher import FrameworkComparator, StructureMatcher
    a, b, kind = args
    try:
        sa, sb = _load(a), _load(b)
        sm = StructureMatcher() if kind == "species" else StructureMatcher(comparator=FrameworkComparator())
        return bool(sm.fit(sa, sb))
    except Exception:  # noqa: BLE001
        return None


def match_many(pairs, workers):
    with Pool(workers) as pool:
        return pool.map(_match, pairs, chunksize=20)


# ------------------------------------------------------------------ the checks
def run(workers: int = 4, log=print) -> int:
    t0 = time.time()
    ref, MA = load_mp()
    gids, GA = load_gnome()
    ok_mp = ~np.isnan(MA).any(axis=1)
    ok_g = ~np.isnan(GA).any(axis=1)
    mp_index = LinfIndex(MA[ok_mp])
    mp_rows = np.flatnonzero(ok_mp)
    by_formula = defaultdict(list)
    for i in mp_rows:
        by_formula[ref.at[i, "formula"]].append(i)
    checks, claims_out = [], []
    summary = pd.read_csv(manifest.path("gnome/stable_materials_summary.csv"))
    summary = summary.set_index("MaterialId")
    log(f"loaded: MP {len(ref)} ({int(ok_mp.sum())} with AMD), GNoME {len(gids)} ({int(ok_g.sum())} with AMD)")

    # ---- MG-2 novelty: same formula candidates, then StructureMatcher on every candidate pair
    cand = []
    for gi in np.flatnonzero(ok_g):
        f = gids.at[gi, "formula"]
        for mi in by_formula.get(f, ()):
            d = float(np.max(np.abs(GA[gi] - MA[mi])))
            if d <= 0.1:
                cand.append((gi, mi, d))
    log(f"MG-2: {len(cand)} same-formula candidate pairs within 0.1 Å ({time.time() - t0:.0f}s)")
    need_mp = sorted({ref.at[mi, "material_id"] for _, mi, _ in cand})
    mp_struct = _mp_structures(need_mp)
    mp_dicts = {k: v.as_dict() for k, v in mp_struct.items()}
    jobs = [(gids.at[gi, "material_id"], mp_dicts[ref.at[mi, "material_id"]], "species") for gi, mi, _ in cand]
    res = match_many(jobs, workers)
    same = defaultdict(list)
    for (gi, mi, d), r in zip(cand, res):
        if r:
            same[gi].append((mi, d))
    log(f"MG-2: {len(same)} GNoME entries match an MP entry ({time.time() - t0:.0f}s)")

    # local novelty distance (raw AMD, any chemistry) and prototype screen (normalised AMD, different formula)
    GN = normalised(GA, gids["nsites"].replace("", np.nan).astype(float), gids["volume"].replace("", np.nan).astype(float))
    MN = normalised(MA, ref["nsites"].astype(float), ref["volume"].astype(float))
    proto_index = LinfIndex(MN[ok_mp])
    nearest_any, proto = {}, {}
    for gi in np.flatnonzero(ok_g):
        (j, d), = mp_index.nearest(GA[gi], 1)
        nearest_any[gi] = (int(mp_rows[j]), d)
        f = gids.at[gi, "formula"]
        excl = {int(np.searchsorted(mp_rows, x)) for x in by_formula.get(f, ())}
        (j2, d2), = proto_index.nearest(GN[gi], 1, exclude=excl)
        proto[gi] = (int(mp_rows[j2]), d2)
    log(f"MG-2: nearest neighbours done ({time.time() - t0:.0f}s)")

    # sample of the prototype screen confirmed by StructureMatcher (framework comparator)
    screened = sorted(gi for gi, (_, d) in proto.items() if d <= PROTO_TAU and gi not in same)
    rng = random.Random(7)
    sample = rng.sample(screened, min(2000, len(screened)))
    smp_mp = _mp_structures(sorted({ref.at[proto[gi][0], "material_id"] for gi in sample}))
    pres = match_many([(gids.at[gi, "material_id"], smp_mp[ref.at[proto[gi][0], "material_id"]].as_dict(),
                        "framework") for gi in sample], workers)
    proto_yes, proto_n = sum(1 for r in pres if r), sum(1 for r in pres if r is not None)
    proto_agree = proto_yes / max(1, proto_n)
    log(f"MG-2: prototype screen sample agreement {proto_agree:.3f} ({time.time() - t0:.0f}s)")

    rows, mism, nc_same, cls_count = [], [], [], Counter()
    for gi in np.flatnonzero(ok_g):
        mid = gids.at[gi, "material_id"]
        if gi in same:
            # dating tiers (addendum v2.3): own snapshot file > dated before the snapshot > ICSD-linked > undated
            def tier(mi):
                if str(ref.at[mi, "in_gnome_snapshot"]) == "True":
                    return 1, "in the release's own MP snapshot file"
                c = ref.at[mi, "created_at"]
                if c and c < SNAPSHOT_DATE:
                    return 2, f"in MP before the snapshot (created {c})"
                if ref.at[mi, "icsd"]:
                    return 3, "experimentally reported structure (ICSD-linked in MP), date unknown"
                return 4, "no creation date before the snapshot"
            mi, d = min(same[gi], key=lambda x: (tier(x[0])[0], x[1]))
            t, why = tier(mi)
            row = {"id": mid, "class": "same_structure_known", "mp_id": ref.at[mi, "material_id"], "amd_linf": d,
                   "tier": t, "dating": why, "mp_created_at": ref.at[mi, "created_at"], "mp_icsd": ref.at[mi, "icsd"],
                   "mp_theoretical": ref.at[mi, "theoretical"], "mp_deprecated": str(ref.at[mi, "deprecated"]) == "True"}
            if t <= 3:
                mism.append(row)
            else:
                nc_same.append(row)
        elif proto[gi][1] <= PROTO_TAU:
            mi, d = proto[gi]
            row = {"id": mid, "class": "prototype_by_amd_screen", "mp_id": ref.at[mi, "material_id"],
                   "normalised_amd_linf": d}
        else:
            row = {"id": mid, "class": "novel_by_these_tests"}
        mi, d = nearest_any[gi]
        row.update(local_novelty_distance=round(d, 6), nearest_mp=ref.at[mi, "material_id"],
                   nearest_mp_icsd=bool(ref.at[mi, "icsd"]))
        cls_count[row["class"]] += 1
        rows.append(row)
    lnd = np.array([r["local_novelty_distance"] for r in rows])
    icsd_known = sum(1 for r in mism if r["mp_icsd"])
    tiers = Counter(r["tier"] for r in mism)
    checks.append(check("MG-2", "Novelty: no released GNoME material is the same structure as a Materials Project "
                        f"entry created before GNoME's candidate snapshot ({SNAPSHOT_DATE})", len(rows), mism,
                        note=f"classes: {dict(cls_count)}; conflicts by dating tier (1 own snapshot file, 2 dated before "
                             f"{SNAPSHOT_DATE}, 3 ICSD-linked, date unknown): {dict(sorted(tiers.items()))}; same structure "
                             f"but no date before the snapshot (not comparable): {len(nc_same)}; of the conflicts, {icsd_known} match an "
                             f"MP entry linked to ICSD (experimentally reported). Prototype screen: normalised AMD <= "
                             f"{PROTO_TAU}; StructureMatcher (framework) agreed on {proto_yes} of {proto_n} sampled pairs "
                             f"({proto_agree:.2%}). Local novelty distance (Å): median {np.median(lnd):.4f}, 5% {np.quantile(lnd, .05):.4f},"
                             f" share <= 0.01 {np.mean(lnd <= 0.01):.1%}, <= 0.05 {np.mean(lnd <= 0.05):.1%}"))

    # ---- MG-1 duplicates within a release
    dup = {}
    g_index = LinfIndex(GA[ok_g])
    g_rows = np.flatnonzero(ok_g)
    rng_pairs = np.random.default_rng(7)
    for delta in DELTAS:
        if delta >= 0.05:
            q = rng_pairs.choice(len(g_rows), 2000, replace=False)
            cnt = sum(len(g_index.tree.query_ball_point(GA[g_rows[i], PROJ], r=delta, p=np.inf)) - 1 for i in q)
            est = cnt / 2000 * len(g_rows) / 2
            if est > 3e7:
                dup[str(delta)] = {"not_computed": f"estimated {est:,.0f} candidate pairs (5-coordinate bound)"}
                log(f"MG-1: delta {delta}: skipped, estimated {est:,.0f} pairs")
                continue
        P = g_index.pairs_within(delta)
        dup[str(delta)] = {"pairs": int(len(P)), **groups(len(g_rows), P)}
        if delta in (0.001, 0.01):
            sel = np.arange(len(P)) if delta == 0.001 else np.sort(rng_pairs.choice(len(P), min(2000, len(P)),
                                                                                   replace=False))
            ids_ab = [(gids.at[g_rows[P[k][0]], "material_id"], gids.at[g_rows[P[k][1]], "material_id"]) for k in sel]
            ms = match_many([(x, y, "species") for x, y in ids_ab], workers)
            mf = match_many([(x, y, "framework") for x, y in ids_ab], workers)
            key = "all" if delta == 0.001 else "sample"
            for name, res_ in (("species", ms), ("framework", mf)):
                ok = [P[k] for k, r in zip(sel, res_) if r]
                n_t = sum(1 for r in res_ if r is not None)
                rate = len(ok) / max(1, n_t)
                z = 1.96
                lo = (rate + z * z / (2 * n_t) - z * ((rate * (1 - rate) + z * z / (4 * n_t)) / n_t) ** 0.5) / (1 + z * z / n_t) if n_t else 0
                hi = (rate + z * z / (2 * n_t) + z * ((rate * (1 - rate) + z * z / (4 * n_t)) / n_t) ** 0.5) / (1 + z * z / n_t) if n_t else 0
                entry = {"tested": n_t, "confirmed": len(ok), "rate": round(rate, 4),
                         "wilson95": [round(lo, 4), round(hi, 4)]}
                if key == "all":
                    entry.update(groups(len(g_rows), ok))
                dup[f"{delta}_{key}_confirmed_{name}"] = entry
        log(f"MG-1: delta {delta}: {dup[str(delta)]} ({time.time() - t0:.0f}s)")
    # exploratory (not preregistered): geometrically identical entries, AMD L∞ ≤ 1e-5 Å, all pairs confirmed
    P = g_index.pairs_within(1e-5)
    ids_ab = [(gids.at[g_rows[a], "material_id"], gids.at[g_rows[b], "material_id"]) for a, b in P]
    mf = match_many([(x, y, "framework") for x, y in ids_ab], workers)
    okf = [p for p, r in zip(P, mf) if r]
    same_formula = sum(1 for a, b in P if gids.at[g_rows[a], "formula"] == gids.at[g_rows[b], "formula"])
    dup["1e-05_exploratory"] = {"pairs": int(len(P)), "same_reduced_formula": same_formula,
                                "confirmed_framework": len(okf), **groups(len(g_rows), okf)}
    log(f"MG-1: exploratory 1e-5: {dup['1e-05_exploratory']} ({time.time() - t0:.0f}s)")
    legacy = pd.read_csv(manifest.path("gnome/legacy/2023-11-29_summary.csv"), usecols=["MaterialId"])
    in1 = set(legacy["MaterialId"])
    sub = [i for i, gi in enumerate(g_rows) if gids.at[gi, "material_id"] in in1]
    dup1 = {}
    if sub:
        idx1 = LinfIndex(GA[g_rows[sub]])
        for delta in (0.001, 0.01):  # AMD candidates only (unconfirmed); larger δ as for the current release
            P = idx1.pairs_within(delta)
            dup1[str(delta)] = {"pairs": int(len(P)), **groups(len(sub), P)}
    checks.append(check("MG-1", "Duplicates within the release (AMD L∞ ≤ δ; groups are connected components). Descriptive: "
                        "compared in kind with Widdowson et al. 2026, Table 6 (GNoME2 geometric matches: 613 groups / "
                        "1,328 entries at 1e-4; 958 / 2,107 at 1e-3; 24,194 / 108,286 at 1e-2; no geochemical match up "
                        "to 1e-2)",
                        int(ok_g.sum()), [], note=json.dumps({"current_release": dup,
                                                               "release_2023_ids_still_present": {"ids": len(sub),
                                                                                                  "of": len(in1),
                                                                                                  **dup1}})))

    # ---- MG-3 bond geometry, MG-4 radioactive flag
    bf = gids[gids["min_ratio"] != ""].copy()
    for c in ("min_ratio", "frac_dev_gt_0.30", "mean_abs_dev", "max_abs_dev"):
        bf[c] = bf[c].astype(float)
    flag_short = bf[bf["min_ratio"] < 0.60]
    flag_dev = bf[bf["frac_dev_gt_0.30"] > 0.25]
    exc = [{"id": r.material_id, "min_ratio": r.min_ratio, "frac_dev_gt_0.30": r["frac_dev_gt_0.30"],
            "flag": ("short" if r.min_ratio < 0.60 else "") + (" deviating" if r["frac_dev_gt_0.30"] > 0.25 else "")}
           for _, r in pd.concat([flag_short, flag_dev]).drop_duplicates("material_id").iterrows()]
    checks.append(check("MG-3", "Kurlin condition 4 (bond geometry): no contact < 0.60 of the covalent sum, and no "
                        "structure with > 25% of bonds deviating by > 0.30", len(bf), exc,
                        note=f"structures with bond statistics: {len(bf)}; mean |d/(r_i+r_j) - 1| median "
                             f"{bf['mean_abs_dev'].median():.3f}; flags: short {len(flag_short)}, deviating "
                             f"{len(flag_dev)}; no radius or no bond: {int((gids['min_ratio'] == '').sum())}"))
    radio = gids[gids["radioactive"] != ""]
    checks.append(check("MG-4", "Kurlin condition 2 (utility): not_checkable (expert judgement); deterministic part: "
                        "entries containing an element with no stable isotope (Tc, Pm, Z ≥ 84)", len(gids), [],
                        note=f"{len(radio)} of {len(gids)} entries ({len(radio) / len(gids):.1%}) contain Tc, Pm or an "
                             f"element with Z ≥ 84; by element: "
                             f"{dict(Counter(e for s in radio['radioactive'] for e in s.split(';')).most_common(12))}. "
                             "Widdowson et al. 2026 also count Bi (weakly radioactive), so their totals are larger."))

    # ---- MG-5 energy comparability for same-structure matches
    diffs = []
    for gi, lst in same.items():
        mid = gids.at[gi, "material_id"]
        if mid not in summary.index:
            continue
        g = summary.at[mid, "Formation Energy Per Atom"]
        for mi, _ in lst[:1]:
            m = ref.at[mi, "formation_energy_per_atom"]
            if g != "" and m != "" and pd.notna(g) and pd.notna(m):
                diffs.append(float(g) - float(m))
    diffs = np.array(diffs)
    checks.append(check("MG-5", "Energy comparability: GNoME vs MP formation energies for the same structure are "
                        "not_comparable(pseudopotentials for Ga, Ge, Li, Mg, Na; MP2020 corrections; MP version)",
                        len(diffs), [], note=(f"pairs: {len(diffs)}; GNoME − MP formation energy per atom (eV): median "
                                              f"{np.median(diffs):.4f}, 5–95% [{np.quantile(diffs, .05):.4f}, "
                                              f"{np.quantile(diffs, .95):.4f}], |diff| > 0.05: {np.mean(np.abs(diffs) > 0.05):.1%}")
                        if len(diffs) else "no pairs"))

    # ---- MG-6 A-Lab
    alab = alab_cards(ref, MA, mp_index, mp_rows, by_formula)
    checks.append(alab["check"])
    claims_out += alab["claims"]
    claims_out.append(claim("MG-C1", BLOG, "380,000 ... new materials / 2.2 million new crystals",
                            f"Released GNoME materials are new relative to known structures (MP as of {SNAPSHOT_DATE})",
                            "mismatch" if mism else "matches",
                            f"{len(mism)} of {len(rows)} released entries are the same structure (StructureMatcher) as an MP "
                            f"entry created before {SNAPSHOT_DATE}; {icsd_known} of those MP entries are ICSD-linked. "
                            f"{len(nc_same)} more match MP entries created later (not comparable).",
                            {"conflicts": len(mism), "icsd_linked": icsd_known}))

    claims_out.append(claim("MG-C2", "https://github.com/google-deepmind/materials_discovery/blob/main/DATASET.md",
                            "We have updated this csv to ensure minimal overlap with newer versions of external datasets "
                            "such as OQMD and MP, based on snapshots in June 2024.",
                            "The current release has minimal overlap with MP (June 2024 snapshot)",
                            "not_comparable", f"{len(same)} of {len(rows)} entries are the same structure (StructureMatcher) "
                            "as an entry of MP 2022-10-28, which is contained in MP as of June 2024. 'Minimal' has no stated "
                            "threshold.", {"same_structure_in_mp_2022": len(same)},
                            condition="no threshold stated for 'minimal'"))

    # ---- MG-7 claim cards v2 (data/derived, never committed: GNoME data is CC BY-NC)
    cards = pd.DataFrame(rows)
    cards.to_csv(OUT / "gnome_claim_cards_v2.csv.gz", index=False)
    results = {"module": "materials",
               "inputs": {k: v.get("tree_sha256") or v.get("sha256") for k, v in manifest.load().get("files", {}).items()
                          if k.startswith(("mp/", "alab/", "gnome/by_id", "gnome/stable_materials_summary"))},
               "checks": checks, "claims": claims_out,
               "novelty_conflicts": mism, "alab_targets": alab["rows"],
               "attribution": "GNoME (Google DeepMind, CC BY-NC 4.0; data not redistributed); Materials Project "
                              "(CC BY 4.0); A-Lab, Szymanski et al. Nature 624, 86 (2023), CC BY 4.0. AMD invariant: "
                              "Widdowson et al. (2022); necessary conditions: Widdowson, Kurlina, Anosova, Kurlin (2026)."}
    digest = write_results(manifest.RESULTS / "materials" / "results.json", results)
    log(f"materials: {len(checks)} checks; results hash {digest[:16]} ({time.time() - t0:.0f}s)")
    for c in checks:
        log(f"  {c['id']}: {c['verdict']} n={c['n_checked']} exc={c['n_exceptions']}  {c['note'][:200]}")
    return 0


def alab_cards(ref, MA, mp_index, mp_rows, by_formula):
    z = zipfile.ZipFile(manifest.path("alab/supplementary_data.zip"))
    targets = list(csv.DictReader(io.StringIO(z.read("20230502 Synthesis Results with Recipes.csv").decode("latin-1"))))
    lit = alab_literature([t["Target"] for t in targets])
    pos = {m: i for i, m in enumerate(ref["material_id"])}
    icsd_rows = [i for i in mp_rows if ref.at[i, "icsd"]]
    icsd_index = LinfIndex(MA[icsd_rows])
    rows = []
    for t in targets:
        mid = t["Materials Project ID"].strip()
        r = {"target": t["Target"], "result": t["Result"], "mp_id": mid, "literature": lit.get(t["Target"], "missing")}
        i = pos.get(mid)
        if i is None:
            r["in_mp_2022"] = False
        else:
            r.update(in_mp_2022=True, theoretical=ref.at[i, "theoretical"], icsd=ref.at[i, "icsd"],
                     created_at=ref.at[i, "created_at"])
            if not np.isnan(MA[i]).any():
                near = icsd_index.nearest(MA[i], 2)
                near = [(icsd_rows[j], d) for j, d in near if icsd_rows[j] != i][:1]
                if near:
                    j, d = near[0]
                    r.update(nearest_icsd_linked=ref.at[j, "material_id"], nearest_icsd_formula=ref.at[j, "formula"],
                             nearest_icsd_amd_linf=round(d, 6))
                same_f = [j for j in by_formula.get(ref.at[i, "formula"], ()) if j != i and ref.at[j, "icsd"]]
                r["same_formula_icsd_linked_in_mp"] = [ref.at[j, "material_id"] for j in same_f]
        rows.append(r)
    made = [r for r in rows if r["result"].startswith("Success")]
    with_lit = [r for r in made if r["literature"] != "no_literature_found"]
    icsd_self = [r for r in rows if r.get("icsd")]
    blog = (manifest.path("docs/gnome_blog.html")).read_text(encoding="utf-8", errors="replace")
    blog_says = "more than 41 new materials" in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", blog))
    corr = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", manifest.path("alab/correction.html").read_text(
        encoding="utf-8", errors="replace")))
    art = manifest.path("alab/article.html").read_text(encoding="utf-8", errors="replace")
    og = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]*)"', art)
    og_text = og.group(1) if og else ""
    abstract_36 = "realized 36 compounds from a set of 57 targets" in re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", art))
    claims = [
        claim("AL-C1", BLOG, "successfully synthesized more than 41 new materials",
              "The A-Lab result cited in the GNoME blog agrees with the A-Lab paper as corrected (19 Jan 2026)",
              "mismatch" if blog_says and "36 of its 40 reported successes" in corr else "matches",
              "The blog says 'more than 41 new materials'. The Author Correction (doi:10.1038/s41586-025-09992-y) "
              "says the platform's conclusion held for 36 of its 40 reported successes, and that the novelty claims "
              "meant 'new to the prediction platform, not necessarily new to science'. The corrected abstract reads "
              f"'realized 36 compounds from a set of 57 targets' (found: {abstract_36}). The A-Lab supplementary "
              f"literature table lists prior reports for {len(with_lit)} of the {len(made)} targets marked Success.",
              {"blog_sentence_present": blog_says}),
        claim("AL-C2", "https://www.nature.com/articles/s41586-023-06734-w", og_text[:160],
              "The article page's summary metadata agrees with its corrected abstract",
              "mismatch" if ("41 novel compounds" in og_text and abstract_36) else "matches",
              "The page's og:description (shown in link previews) still says '41 novel compounds from a set of 58 "
              "targets'; the corrected abstract on the same page says 36 of 57. This is publisher metadata, not a "
              "DeepMind release; noted for the authors.", {}),
    ]
    exc = [r for r in rows if r["result"].startswith("Success") and r["literature"] != "no_literature_found"]
    chk = check("MG-6", "A-Lab targets reported as made: is each one new to science? (supplementary literature table, "
                "MP 2022-10-28 ICSD links, nearest ICSD-linked MP structure)", len(rows), exc,
                note=f"{len(rows)} targets; results {dict(Counter(r['result'] for r in rows))}; literature classes "
                     f"{dict(Counter(r['literature'] for r in rows))}; targets whose own MP entry is ICSD-linked: "
                     f"{len(icsd_self)}. The paper's correction already states novelty meant 'new to the prediction "
                     "platform'; these rows are the per-target evidence.")
    return {"check": chk, "claims": claims, "rows": rows}


def alab_literature(targets):
    import pypdf
    r = pypdf.PdfReader(str(manifest.path("alab/esm_si.pdf")))
    txt = "\n".join((r.pages[i].extract_text() or "") for i in range(len(r.pages)))
    t3 = txt[txt.find("Supplementary Table 3"):txt.find("Supplementary Table 4 |")]
    lines = t3.splitlines()
    pos = {}
    for i, line in enumerate(lines):
        s = line.strip()
        for tg in targets:
            if s == tg or s.startswith(tg + " "):
                pos.setdefault(tg, i)
    order = sorted(pos.items(), key=lambda kv: kv[1])
    out = {}
    for k, (tg, i) in enumerate(order):
        j = order[k + 1][1] if k + 1 < len(order) else len(lines)
        b = " ".join(x.strip() for x in lines[i:j])
        code = re.findall(r"(ICSD|MPDS)\s*([A-Z]?\d{4,})", b)
        nolit = "No literature found" in b
        out[tg] = "no_literature_found" if nolit and not code else "literature_with_database_code" if code \
            else "literature_without_code"
    return out
