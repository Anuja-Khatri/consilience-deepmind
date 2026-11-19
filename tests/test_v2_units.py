"""Unit tests for the v2 modules on small synthetic inputs (no release data used)."""
import numpy as np
from pymatgen.core import Lattice, Structure

from cdm.alphaevolve import pages as P
from cdm.materials.amd import amd, amd_and_bonds, linf
from cdm.materials.run import LinfIndex, groups


def _nacl():
    return Structure.from_spacegroup("Fm-3m", Lattice.cubic(5.64), ["Na", "Cl"], [[0, 0, 0], [0.5, 0.5, 0.5]])


def test_amd_is_cell_invariant():
    s = _nacl()
    a = amd(s)
    assert linf(a, amd(s * (2, 1, 1))) < 1e-9
    assert linf(a, amd(s.get_primitive_structure())) < 1e-9
    assert abs(a[0] - 2.82) < 1e-9  # nearest neighbour at a/2


def test_bond_geometry_fields():
    _, b = amd_and_bonds(_nacl())
    assert b["bonds"] > 0 and 0.5 < b["min_ratio"] < 1.5


def test_linf_index_exact():
    rng = np.random.default_rng(0)
    A = rng.random((500, 100)).cumsum(axis=1)
    idx = LinfIndex(A)
    x = A[17] + 0.001
    (j, d), = idx.nearest(x, 1)
    brute = np.max(np.abs(A - x), axis=1)
    assert j == int(np.argmin(brute)) and abs(d - brute.min()) < 1e-12
    P_ = idx.pairs_within(0.5)
    want = {(i, k) for i in range(500) for k in range(i + 1, 500) if np.max(np.abs(A[i] - A[k])) <= 0.5}
    assert {tuple(map(int, p)) for p in P_} == want


def test_groups():
    g = groups(6, [(0, 1), (1, 2), (4, 5)])
    assert g == {"groups_size_ge2": 2, "entries_in_groups": 5, "excess": 3, "largest_group": 3}


def test_arithmetic_statements():
    st = P.arithmetic_statements(r"<td>$\pi/2 = 1.57059$</td> and $\log 16/\pi =0.88254$ and $$x^2$$")
    by = {a["stated"]: a for a in st}
    assert not P.agrees("1.57059", by["1.57059"]["value"])[0]
    assert P.agrees("0.88254", by["0.88254"]["value"])[0]


def test_table_lint_and_parse():
    html = ("<table><caption>Upper bounds for $C$</caption><tr><th>B</th></tr>"
            "<tr><td>$1.5$</td><td>Georgiev-Gómez-Serrano-Tao-Wagner</td><td>14 May 2025</td>"
            "<tr><td>$1.4$</td><td>Other</td><td>Jan 2026</td></tr></tr></table>")
    assert len(P.lint_html(html)) == 2
    t = P.parse_tables(html)[0]
    assert t["better"] == "smaller" and len(t["rows"]) == 2
    assert P.parse_date("Nov 2024 / 10 Aug 2025") == (2025, 8, 10)
