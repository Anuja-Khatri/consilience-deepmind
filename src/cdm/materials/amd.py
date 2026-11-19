"""The average minimum distance (AMD) invariant of a periodic crystal, written from its published definition.

Widdowson, Mosca, Pulido, Kurlin, Cooper, "Average minimum distances of periodic point sets: fundamental invariants
for mapping all periodic crystals", MATCH Commun. Math. Comput. Chem. 87 (2022). For a crystal with motif points
p_1..p_m in a unit cell, let d_ij be the distance from p_i to its j-th nearest neighbour in the infinite crystal
(j = 1..k, the point itself excluded). Then AMD_j = (1/m) * sum_i d_ij. AMD is independent of the choice of unit cell,
is continuous under perturbations, and the L-infinity distance between AMD vectors is a lower bound for the
bottleneck distance between the point sets (so a large AMD distance proves two structures differ).

No third-party AMD code is used. Neighbours come from pymatgen's periodic neighbour search.
"""
from __future__ import annotations

import math

import numpy as np

K = 100


def amd(structure, k: int = K) -> np.ndarray:
    """AMD of order k (Å). Atom types are ignored, as in the definition."""
    n = len(structure)
    vol = structure.lattice.volume
    # radius expected to hold ~2.2k neighbours at the structure's mean density, grown until every site has k
    r = (3 * 2.2 * (k + 1) * vol / (4 * math.pi * n)) ** (1 / 3)
    for _ in range(8):
        centers, _points, _images, dists = structure.get_neighbor_list(r, exclude_self=True)
        counts = np.bincount(centers, minlength=n)
        if counts.min() >= k:
            break
        r *= 1.4
    else:
        raise RuntimeError("neighbour search did not reach k neighbours")
    order = np.lexsort((dists, centers))
    c, d = centers[order], dists[order]
    starts = np.searchsorted(c, np.arange(n))
    rows = np.stack([d[s:s + k] for s in starts])  # the pointwise distance distribution (PDD) rows, m x k
    return rows.mean(axis=0)


def linf(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.max(np.abs(a - b)))


_RADIUS = None


def amd_and_bonds(structure, k: int = K):
    """AMD plus Kurlin condition 4 (bond geometry): for every atom pair within 1.25 x the sum of covalent radii
    (Cordero 2008, as provided by pymatgen), the ratio d / (r_i + r_j). Each bond is seen from both ends; the
    statistics are over these directed pairs, so every bond counts twice, equally."""
    global _RADIUS
    if _RADIUS is None:
        from pymatgen.analysis.molecule_structure_comparator import CovalentRadius
        _RADIUS = CovalentRadius.radius
    n = len(structure)
    vol = structure.lattice.volume
    r = (3 * 2.2 * (k + 1) * vol / (4 * math.pi * n)) ** (1 / 3)
    for _ in range(8):
        centers, points, _images, dists = structure.get_neighbor_list(r, exclude_self=True)
        counts = np.bincount(centers, minlength=n)
        if counts.min() >= k:
            break
        r *= 1.4
    else:
        raise RuntimeError("neighbour search did not reach k neighbours")
    order = np.lexsort((dists, centers))
    c, d = centers[order], dists[order]
    starts = np.searchsorted(c, np.arange(n))
    a = np.stack([d[s:s + k] for s in starts]).mean(axis=0)
    syms = [s.specie.symbol for s in structure]
    missing = sorted({s for s in syms if s not in _RADIUS})
    if missing:
        return a, {"bonds": "", "min_ratio": "", "mean_abs_dev": "", "max_abs_dev": "", "frac_dev_gt_0.30": "",
                   "bond_note": "no covalent radius for " + ",".join(missing)}
    rad = np.array([_RADIUS[s] for s in syms])
    rsum = rad[centers] + rad[points]
    sel = dists <= 1.25 * rsum
    ratio = dists[sel] / rsum[sel]
    if ratio.size == 0:
        return a, {"bonds": 0, "min_ratio": "", "mean_abs_dev": "", "max_abs_dev": "", "frac_dev_gt_0.30": "",
                   "bond_note": "no pair within 1.25 x covalent sum"}
    dev = np.abs(ratio - 1)
    return a, {"bonds": int(ratio.size // 2), "min_ratio": round(float(ratio.min()), 6),
               "mean_abs_dev": round(float(dev.mean()), 6), "max_abs_dev": round(float(dev.max()), 6),
               "frac_dev_gt_0.30": round(float((dev > 0.30).mean()), 6), "bond_note": ""}
