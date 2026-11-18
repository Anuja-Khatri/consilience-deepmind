"""G5: one "new stable material" claim card per entry of the current release.

The card states exactly what the claim rests on. The full ledger is written to data/derived/
(not committed: derived from CC BY-NC 4.0 data); results.json keeps the summary counts.
"""
from __future__ import annotations

import json

import pandas as pd

from .. import manifest
from ..receipts import canonical_json, sha256_text
from . import table as T

NEAR_DUP = "not_checked_here (see Widdowson, Kurlina, Anosova and Kurlin, arXiv 2610.13885)"
ICSD = "not_checkable (ICSD is not openly available)"


def build(versions: dict, r2: pd.DataFrame, cif: pd.DataFrame | None, g3_exceptions: dict) -> tuple[pd.DataFrame, dict]:
    cur = versions[T.CURRENT]
    df = pd.DataFrame({"material_id": cur["MaterialId"], "composition": cur["Composition"],
                       "e_above_hull_all": cur[T.ALL], "e_above_hull_mp": cur[T.MP],
                       "e_above_hull_mp_oqmd": cur[T.MPO]})
    for label in T.VERSIONS:
        df[f"in_{label}"] = df["material_id"].isin(set(versions[label]["MaterialId"]))
    df["on_hull_pbe"] = df["e_above_hull_all"] <= T.ON_HULL
    df["within_1mev_pbe"] = df["e_above_hull_all"] <= T.WITHIN_1MEV
    df["below_mp_hull"] = df["e_above_hull_mp"] < -T.ON_HULL  # the "...MP" column; its MP snapshot is not documented
    rmap = r2.set_index("MaterialId")[T.ALL]
    rv = df["material_id"].map(rmap)
    df["r2scan"] = rv.map(lambda v: "not_computed" if pd.isna(v) else ("on_hull" if v <= T.ON_HULL else f"above_hull({v:.4g})"))
    if cif is not None:
        c = cif.set_index("id")
        rho = df["material_id"].map(c["rho"])
        df["geometry"] = rho.map(lambda v: "not_checked" if pd.isna(v) else ("short_contact(%.3f)" % v if v < 0.60 else "ok"))
    else:
        df["geometry"] = "not_checked"
    df["table_vs_cif"] = df["material_id"].map(lambda i: g3_exceptions.get(i, "consistent" if cif is not None else "not_checked"))
    df["novelty_vs_icsd"] = ICSD
    df["near_duplicates"] = NEAR_DUP

    def summary(r):
        parts = ["on the Dec-2024 PBE hull" if r.on_hull_pbe else "within 1 meV/atom of the Dec-2024 PBE hull"]
        parts.append("below the Materials Project hull ('...MP' column)" if r.below_mp_hull else "not below the Materials Project hull alone ('...MP' column)")
        parts.append({"not_computed": "r2SCAN not computed", "on_hull": "on the r2SCAN hull"}.get(r.r2scan, "above the r2SCAN hull"))
        return "; ".join(parts)
    df["claim_holds_under"] = df.apply(summary, axis=1)
    cols = list(df.columns)
    df["card_hash"] = [sha256_text(canonical_json(dict(zip(cols, row)))) for row in df[cols].itertuples(index=False)]

    counts = {
        "cards": len(df),
        "on_hull_pbe": int(df.on_hull_pbe.sum()),
        "within_1mev_not_on_hull": int((df.within_1mev_pbe & ~df.on_hull_pbe).sum()),
        "below_mp_hull": int(df.below_mp_hull.sum()),
        "r2scan": {k: int(v) for k, v in df["r2scan"].map(lambda s: s.split("(")[0]).value_counts().items()},
        "geometry": {k: int(v) for k, v in df["geometry"].map(lambda s: s.split("(")[0]).value_counts().items()},
        "table_vs_cif": {k: int(v) for k, v in df["table_vs_cif"].map(lambda s: s.split("(")[0]).value_counts().items()},
        "claim_holds_under": {k: int(v) for k, v in df["claim_holds_under"].value_counts().items()},
        "in_every_release": int(df[[f"in_{l}" for l in T.VERSIONS]].all(axis=1).sum()),
    }
    out = manifest.DATA / "derived" / "gnome_claim_cards.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    counts["ledger_sha256"] = sha256_text(out.read_text(encoding="utf-8"))
    return df, counts
