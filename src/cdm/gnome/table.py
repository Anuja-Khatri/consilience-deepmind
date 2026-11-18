"""G2: table integrity, every row of a GNoME summary file. See PREREGISTRATION.md for tolerances."""
from __future__ import annotations

import ast
import json
from functools import lru_cache

import numpy as np
import pandas as pd
from pymatgen.core import Composition
from pymatgen.symmetry.groups import SpaceGroup

from .. import manifest
from ..verdicts import check

NA = 6.02214076e23
ON_HULL = 5e-5
WITHIN_1MEV = 1e-3

VERSIONS = {  # label -> (input name, release criterion on 'All')
    "2023-11-29": ("gnome/legacy/2023-11-29_summary.csv", ON_HULL),
    "2023-12-01": ("gnome/legacy/2023-12-01_summary.csv", ON_HULL),
    "2024-08-21": ("gnome/legacy/2024-08-21_summary.csv", WITHIN_1MEV),
    "2024-12-09": ("gnome/stable_materials_summary.csv", WITHIN_1MEV),
}
CURRENT = "2024-12-09"
ALL = "Decomposition Energy Per Atom All"
MP = "Decomposition Energy Per Atom MP"
MPO = "Decomposition Energy Per Atom MP OQMD"
REL = "Decomposition Energy Per Atom Relative"
DEC = "Decomposition Energy Per Atom"


def load(version: str) -> pd.DataFrame:
    df = pd.read_csv(manifest.path(VERSIONS[version][0]), low_memory=False)
    return df.drop(columns=[c for c in df.columns if c.startswith("Unnamed")]).sort_values("MaterialId").reset_index(drop=True)


def refs() -> dict:
    return json.loads(manifest.path("gnome/elemental_references.json").read_text())


@lru_cache(maxsize=None)
def _comp(formula: str):
    return Composition(formula)


@lru_cache(maxsize=None)
def _sg(symbol: str):
    return SpaceGroup(symbol)


def crystal_system(n: int) -> str:
    return ("triclinic" if n <= 2 else "monoclinic" if n <= 15 else "orthorhombic" if n <= 74 else
            "tetragonal" if n <= 142 else "trigonal" if n <= 167 else "hexagonal" if n <= 194 else "cubic")


def _ex(df, mask, cols, **extra):
    out = []
    for _, r in df.loc[mask, ["MaterialId"] + cols].iterrows():
        e = {"id": r["MaterialId"]}
        for c in cols:
            v = r[c]
            e[c] = v.item() if hasattr(v, "item") else v
        e.update(extra)
        out.append(e)
    return out


def checks(version: str, df: pd.DataFrame | None = None) -> tuple[list, pd.DataFrame]:
    df = load(version) if df is None else df
    n = len(df)
    out = []
    comps = df["Composition"].map(_comp)
    natoms = comps.map(lambda c: c.num_atoms)
    df = df.assign(_natoms=natoms)

    # G2-1 NSites
    m = (df["_natoms"] - df["NSites"]).abs() > 1e-6
    out.append(check("G2-1", "NSites equals the number of atoms in Composition", n, _ex(df, m, ["Composition", "NSites"])))
    # G2-2 reduced formula
    m = pd.Series([_comp(a).reduced_composition != _comp(b).reduced_composition if isinstance(b, str) else True
                   for a, b in zip(df["Composition"], df["Reduced Formula"])], index=df.index)
    out.append(check("G2-2", "Reduced Formula equals the reduced Composition", n, _ex(df, m, ["Composition", "Reduced Formula"])))
    # G2-3 elements
    def els_ok(c, e):
        try:
            return set(map(str, _comp(c).elements)) == set(ast.literal_eval(e))
        except Exception:
            return False
    m = ~pd.Series([els_ok(c, e) for c, e in zip(df["Composition"], df["Elements"])], index=df.index)
    out.append(check("G2-3", "Elements equals the set of elements in Composition", n, _ex(df, m, ["Composition", "Elements"])))
    # G2-4 density in g/cm3
    mass = comps.map(lambda c: float(c.weight))
    dens = mass / NA / (df["Volume"] * 1e-24)
    rel = (dens - df["Density"]).abs() / df["Density"].abs()
    m = rel > 1e-3
    df = df.assign(_dens=dens)
    out.append(check("G2-4", "Density equals mass / (N_A x Volume) in g/cm3 (relative 1e-3)", n,
                     _ex(df, m, ["Density", "_dens"]),
                     note=f"max relative difference {float(rel.max()):.3g}; median {float(rel.median()):.3g}. "
                          "The column is in g/cm3 (see claim G1-05 about the documented unit)"))
    # G2-5 formation energy
    R = refs()
    def ref_e(c):
        try:
            return sum(c[el] * R[str(el)] for el in c.elements)
        except KeyError:
            return np.nan
    eref = comps.map(ref_e)
    fe = (df["Corrected Energy"] - eref) / df["_natoms"]
    d = (fe - df["Formation Energy Per Atom"]).abs()
    unp = [{"id": i, "reason": "element without a published reference energy"} for i in df.loc[eref.isna(), "MaterialId"]]
    m = d > 1e-3
    df = df.assign(_fe=fe)
    out.append(check("G2-5", "Formation Energy Per Atom equals (Corrected Energy - sum of elemental references) / atoms "
                     "(1e-3 eV/atom)", n, _ex(df, m, ["Formation Energy Per Atom", "_fe"]), unp,
                     note=f"max absolute difference {float(d.max()):.3g} eV/atom"))
    # G2-6/7/8 symmetry bookkeeping
    sgn = df["Space Group Number"]
    ok_cs = df["Crystal System"] == sgn.map(lambda x: crystal_system(int(x)) if pd.notna(x) else None)
    out.append(check("G2-6", "Crystal System agrees with Space Group Number", n,
                     _ex(df, ~ok_cs, ["Space Group Number", "Crystal System"])))
    has = df["Space Group"].notna()
    num = df["Space Group"].map(lambda s: _sg(s).int_number if isinstance(s, str) else None)
    m = has & (num != sgn)
    unp = [{"id": i, "reason": "Space Group missing"} for i in df.loc[~has, "MaterialId"]]
    out.append(check("G2-7", "Space Group symbol and number agree", n, _ex(df, m, ["Space Group", "Space Group Number"]), unp))
    pg = df["Space Group"].map(lambda s: _sg(s).point_group if isinstance(s, str) else None)
    m = has & df["Point Group"].notna() & (pg != df["Point Group"])
    df = df.assign(_pg_of_sg=pg)
    out.append(check("G2-8", "Point Group is the point group of the listed Space Group", n,
                     _ex(df, m, ["Space Group", "Point Group", "_pg_of_sg"]),
                     [{"id": i, "reason": "Point Group missing"} for i in df.loc[df["Point Group"].isna(), "MaterialId"]]))
    # G2-9 hull column ordering
    if MPO in df and MP in df:
        m1 = df[ALL] < df[MPO] - ON_HULL
        m2 = df[MPO] < df[MP] - 1e-4
        out.append(check("G2-9", "Hull columns ordered: All >= MP+OQMD (5e-5) and MP+OQMD >= MP (1e-4)", n,
                         _ex(df, m1 | m2, [ALL, MPO, MP])))
    # G2-10 release criterion
    crit = VERSIONS[version][1]
    m = df[ALL] > crit
    out.append(check("G2-10", f"Every row meets the release criterion: All <= {crit} eV/atom", n,
                     _ex(df, m, [ALL]), [{"id": i, "reason": "All missing"} for i in df.loc[df[ALL].isna(), "MaterialId"]]))
    # G2-11 uniqueness
    dup_id = df["MaterialId"].duplicated(keep=False)
    dup_c = df["Composition"].duplicated(keep=False)
    out.append(check("G2-11", "MaterialId and Composition are unique", n,
                     _ex(df, dup_id | dup_c, ["Composition"])))
    # G2-12 descriptive ranges
    m = (df["Volume"] <= 0) | (df["NSites"] < 1)
    if "Bandgap" in df:
        m = m | (df["Bandgap"] < 0)
    out.append(check("G2-12", "Volume > 0, NSites >= 1, Bandgap >= 0 where present", n, _ex(df, m, ["Volume", "NSites"]),
                     note=f"Formation energy range {float(df['Formation Energy Per Atom'].min()):.3f} to "
                          f"{float(df['Formation Energy Per Atom'].max()):.3f} eV/atom (descriptive)"))
    return out, df
