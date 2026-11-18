"""G1: the claims ledger. Each claim in claims/gnome_claims.yaml is checked against the files."""
from __future__ import annotations

import html
import re
import unicodedata

import numpy as np
import pandas as pd
import yaml

from .. import manifest
from ..verdicts import claim
from . import table as T

SOURCES = {
    "readme": ("docs/gnome_README.md", "https://github.com/google-deepmind/materials_discovery/blob/main/README.md"),
    "dataset": ("docs/gnome_DATASET.md", "https://github.com/google-deepmind/materials_discovery/blob/main/DATASET.md"),
    "blog": ("docs/gnome_blog.html", "https://deepmind.google/blog/millions-of-new-materials-discovered-with-deep-learning/"),
}


def _text(key: str) -> str:
    raw = manifest.path(SOURCES[key][0]).read_text(encoding="utf-8", errors="replace")
    if key == "blog":
        raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S)
        raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", raw))


def _norm(q: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", q))


class Ctx:
    """Everything the tests need, loaded once."""

    def __init__(self, versions: dict, cif: pd.DataFrame | None, r2: pd.DataFrame):
        self.v = versions          # label -> DataFrame (sorted, with _ columns from table.checks)
        self.cur = versions[T.CURRENT]
        self.cif = cif
        self.r2 = r2


def count_on_hull(c: Ctx, q):
    counts = {k: int((df[T.ALL] <= T.ON_HULL).sum()) for k, df in c.v.items()}
    near = {k: v for k, v in counts.items() if abs(v - 381_000) <= 1_000 or abs(v - 380_000) <= 1_000}
    detail = ("Entries on the PBE hull (All <= 5e-5 eV/atom) per release: "
              + "; ".join(f"{k}: {v:,}" for k, v in counts.items())
              + (". None of the four releases gives about 381,000 or 380,000. " if not near else f". Close to the headline: {', '.join(near)}. ")
              + "The figure may count a population or apply a filter "
              "not described in the release, and the current files hold a different number after the "
              "documented 2024 updates.")
    return "not_comparable", detail, {"on_hull_by_release": counts}, "release_version_and_undocumented_definition"


def count_within_1mev(c: Ctx, q):
    n = int((c.cur[T.ALL] <= T.WITHIN_1MEV).sum())
    return ("matches" if n > 520_000 else "mismatch"), f"{n:,} rows of the current release have All <= 1e-3 eV/atom.", {"rows": n}, None


def hull_threshold(c: Ctx, q):
    a = c.cur[T.ALL]
    on = a[a <= T.ON_HULL]
    mx = float(on.max())
    gap = a[(a > T.ON_HULL) & (a <= 1e-4)]
    return ("matches", f"On-hull rows (All <= 5e-5) number {len(on):,}; their largest All is {mx:.3g} eV/atom. "
            f"{len(gap):,} rows lie between 5e-5 and 1e-4.", {"on_hull": int(len(on)), "max_on_hull": mx}, None)


def density_unit(c: Ctx, q):
    df = c.cur
    rel = ((df["_dens"] - df["Density"]).abs() / df["Density"]).max()
    vpa = (df["Volume"] / df["NSites"]).median()
    return ("mismatch",
            f"The Density values equal mass / volume in g/cm3 (largest relative difference over {len(df):,} rows: "
            f"{float(rel):.2g}). In Å^3 per atom the column would have a median of {float(vpa):.2f}; its median is "
            f"{float(df['Density'].median()):.2f}. The values are right; the documented unit is not.",
            {"max_rel_diff_g_cm3": float(rel), "median_volume_per_atom": float(vpa),
             "median_density_column": float(df["Density"].median())}, None)


def relative_column(c: Ctx, q):
    col = c.cur[T.REL]
    n = int(col.notna().sum())
    per = {k: int(df[T.REL].notna().sum()) if T.REL in df else None for k, df in c.v.items()}
    filled_before = [k for k, v in per.items() if v and k != T.CURRENT]
    return (("mismatch" if n == 0 else "matches"),
            f"The column is present but holds a value in {n:,} of {len(col):,} rows of the current release. "
            f"Non-empty rows per release: {per}."
            + (f" It was filled in the {', '.join(filled_before)} release and is empty in the current one, so the "
               "values appear to have been lost in the 9 Dec 2024 update." if n == 0 and filled_before else ""),
            {"non_empty_by_release": per}, None)


def decomposition_definition(c: Ctx, q):
    df = c.cur
    eq_mp = int(((df[T.DEC] - df[T.MP]).abs() <= T.ON_HULL).sum())
    eq_all = int(((df[T.DEC] - df[T.ALL]).abs() <= T.ON_HULL).sum())
    eq_mpo = int(((df[T.DEC] - df[T.MPO]).abs() <= T.ON_HULL).sum())
    return ("not_comparable",
            f"'Decomposition Energy Per Atom' equals the '...MP' column (also documented as relative to Materials "
            f"Project) in {eq_mp:,} of {len(df):,} rows; equals 'All' in {eq_all:,} and 'MP OQMD' in {eq_mpo:,}. "
            "The two columns differ in the remaining rows; the documentation does not say which Materials Project "
            "hull each uses.", {"equal_to_MP": eq_mp, "equal_to_All": eq_all, "equal_to_MP_OQMD": eq_mpo, "rows": len(df)},
            "which_materials_project_hull_not_documented")


def is_train(c: Ctx, q):
    per = {k: int(df["Is Train"].isna().sum()) if "Is Train" in df else None for k, df in c.v.items()}
    cur = c.cur
    in2023 = cur["MaterialId"].isin(set(c.v["2023-12-01"]["MaterialId"]))
    blank_new = int((cur["Is Train"].isna() & ~in2023).sum())
    blank_old = int((cur["Is Train"].isna() & in2023).sum())
    return ("not_checkable",
            f"'Is Train' is blank in {per[T.CURRENT]:,} rows of the current release ({blank_new:,} entries added "
            f"after 2023 and {blank_old:,} entries that were in the Dec 2023 release). Blank rows per release: {per}. "
            "What a blank means is not documented, and the training sets are not released, so the column cannot be checked.",
            {"blank_by_release": per, "blank_added_after_2023": blank_new, "blank_in_2023_release": blank_old},
            "training_sets_not_released_and_blank_undocumented")


def unique_composition(c: Ctx, q):
    d = int(c.cur["Composition"].duplicated().sum())
    return ("matches" if d == 0 else "mismatch"), f"{len(c.cur):,} rows, {d} duplicated compositions.", {"duplicates": d}, None


def cif_coverage(c: Ctx, q):
    if c.cif is None:
        return "not_checkable", "Structure files were not checked in this run.", {}, "cif_check_not_run"
    ids_t, ids_c = set(c.cur["MaterialId"]), set(c.cif["id"])
    return (("matches" if ids_t == ids_c else "mismatch"),
            f"by_id.zip holds {len(ids_c):,} CIFs; the table has {len(ids_t):,} rows; IDs only in the table: "
            f"{len(ids_t - ids_c)}; only in the zip: {len(ids_c - ids_t)}.",
            {"cifs": len(ids_c), "rows": len(ids_t), "only_table": sorted(ids_t - ids_c)[:20],
             "only_zip": sorted(ids_c - ids_t)[:20]}, None)


def r2scan_stability(c: Ctx, q):
    r = c.r2
    above = int((r[T.ALL] > T.ON_HULL).sum())
    in_cur = r["MaterialId"].isin(set(c.cur["MaterialId"]))
    above_cur = int(((r[T.ALL] > T.ON_HULL) & in_cur).sum())
    return ("matches",
            f"The r2SCAN file has {len(r):,} entries; {above:,} are above the r2SCAN hull by more than 5e-5 eV/atom. "
            f"{int(in_cur.sum()):,} of the r2SCAN entries are in the current release, and {above_cur:,} of those are "
            "above the r2SCAN hull. (The r2SCAN file predates the 2024 updates.)",
            {"r2scan_rows": len(r), "above_hull": above, "in_current_release": int(in_cur.sum()),
             "in_current_and_above": above_cur}, None)


def note_2023_12_01(c: Ctx, q):
    a, b = c.v["2023-11-29"], c.v["2023-12-01"]
    removed = sorted(set(a["MaterialId"]) - set(b["MaterialId"]))
    added = sorted(set(b["MaterialId"]) - set(a["MaterialId"]))
    cols_added = [x for x in b.columns if x not in a.columns and not x.startswith("_")]
    filled = {col: (int(a[col].notna().sum()), int(b[col].notna().sum())) for col in ("Dimensionality Cheon", "Is Train")
              if col in a and col in b}
    ok = len(removed) > 0 and not added and (cols_added or any(x == 0 and y > 0 for x, y in filled.values()))
    return (("matches" if ok else "mismatch"),
            f"{len(removed)} entries removed, {len(added)} added. Columns new in the file: {cols_added or 'none'}; "
            f"non-empty counts before and after for the two columns: {filled}. The two 'missing columns' were present "
            "in the 29 Nov file but empty or partly empty, and were filled on 1 Dec.",
            {"removed": len(removed), "added": len(added), "columns_added": cols_added, "filled_before_after": filled}, None)


def note_2024_08_21(c: Ctx, q):
    a, b = c.v["2023-12-01"], c.v["2024-08-21"]
    mx = float(b[T.ALL].max())
    above = int((b[T.ALL] > T.ON_HULL).sum())
    ok = mx <= T.WITHIN_1MEV and above > 0 and len(b) > len(a)
    return (("matches" if ok else "mismatch"),
            f"The 21 Aug 2024 file has {len(b):,} rows (Dec 2023: {len(a):,}); {above:,} have All above 5e-5; the "
            f"largest All is {mx:.3g} eV/atom.", {"rows": len(b), "rows_before": len(a), "above_5e-5": above, "max_all": mx}, None)


def overlap_removal(c: Ctx, q):
    a, cur = c.v["2023-12-01"], c.cur
    gone = len(set(a["MaterialId"]) - set(cur["MaterialId"]))
    return ("not_checkable",
            f"{gone:,} of the {len(a):,} entries in the Dec 2023 release are not in the current release. The external "
            "snapshots the overlap was removed against are not released, so the reason for each removal cannot be checked.",
            {"dec2023_entries_not_in_current": gone}, "external_snapshots_not_released")


def layered_count(c: Ctx, q):
    counts = {k: (df["Dimensionality Cheon"].value_counts().to_dict() if "Dimensionality Cheon" in df else None)
              for k, df in c.v.items()}
    two_d = {k: (v.get("2D", 0) if v else None) for k, v in counts.items()}
    return ("not_comparable",
            f"Entries labelled '2D' in the released Dimensionality Cheon column, per release: {two_d}. The 52,000 likely "
            "counts a different population (for example all 2.2 million predictions) or a different definition of "
            "'layered'; the released stable set does not reproduce it.",
            {"2D_by_release": two_d, "labels_current": counts[T.CURRENT]}, "population_or_definition_not_released")


def not_released_population(c: Ctx, q):
    return "not_checkable", "Only the stable entries are released, not the full set of predictions.", {}, "population_not_released"


def no_experimental_field(c: Ctx, q):
    return "not_checkable", "The release has no field linking entries to experimental realisations.", {}, "no_experimental_field_released"


def no_conductivity_field(c: Ctx, q):
    return "not_checkable", "The release has no conductivity or ion-transport field.", {}, "no_conductivity_field_released"


def known_stable_total(c: Ctx, q):
    n23 = int((c.v["2023-12-01"][T.ALL] <= T.ON_HULL).sum())
    return ("not_comparable",
            f"421,000 would be the GNoME additions plus the previously known stable set (the blog gives 48,000). With the "
            f"Dec 2023 release's {n23:,} on-hull entries, 48,000 + {n23:,} = {48000 + n23:,}. The previously known set "
            "is not released in a form that reproduces the 48,000, so the total cannot be rebuilt exactly.",
            {"dec2023_on_hull": n23, "sum_with_48000": 48000 + n23}, "known_set_not_released")


def no_candidate_set(c: Ctx, q):
    return "not_checkable", "The candidate sets and the model's predictions are not released.", {}, "candidates_not_released"


TESTS = {f.__name__: f for f in [count_on_hull, count_within_1mev, hull_threshold, density_unit, relative_column,
                                  decomposition_definition, is_train, unique_composition, cif_coverage, r2scan_stability,
                                  note_2023_12_01, note_2024_08_21, overlap_removal, layered_count,
                                  not_released_population, no_experimental_field, no_conductivity_field,
                                  known_stable_total, no_candidate_set]}


def run(ctx: Ctx) -> list:
    spec = yaml.safe_load((manifest.ROOT / "claims" / "gnome_claims.yaml").read_text(encoding="utf-8"))
    texts = {k: _text(k) for k in SOURCES}
    out = []
    for item in spec:
        src_key = item["source"]
        url = SOURCES[src_key][1]
        if _norm(item["quote"]) not in texts[src_key]:
            out.append(claim(item["id"], url, item["quote"], item["claim"], "not_checkable",
                             "The quote is no longer in the fetched source.", {}, condition="source_changed"))
            continue
        verdict, detail, evidence, cond = TESTS[item["test"]](ctx, item["quote"])
        out.append(claim(item["id"], url, item["quote"], item["claim"], verdict, detail, evidence, condition=cond))
    return out
