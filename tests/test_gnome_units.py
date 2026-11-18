"""Unit tests for the GNoME checks on small synthetic data (no GNoME data is used)."""
import io
import warnings
import zipfile

import numpy as np
import pandas as pd
import pytest
from pymatgen.core import Lattice, Structure

from cdm.gnome import cif as C
from cdm.gnome import table as T
from cdm import manifest

warnings.filterwarnings("ignore")


def _nacl():
    return Structure.from_spacegroup("Fm-3m", Lattice.cubic(5.64), ["Na", "Cl"], [[0, 0, 0], [0.5, 0.5, 0.5]])


def _row(st, mid, **over):
    comp = st.composition
    r = {"Composition": comp.formula.replace(" ", ""), "MaterialId": mid,
         "Reduced Formula": comp.reduced_formula, "Elements": str(sorted(str(e) for e in comp.elements)),
         "NSites": len(st), "Volume": st.volume, "Density": float(st.density), "Point Group": "m-3m",
         "Space Group": "Fm-3m", "Space Group Number": 225, "Crystal System": "cubic",
         "Corrected Energy": -27.0, "Formation Energy Per Atom": None, "Decomposition Energy Per Atom": 0.0,
         "Bandgap": 1.0, "Is Train": True, T.ALL: 0.0, T.REL: np.nan, T.MP: -0.01, T.MPO: -0.005}
    r.update(over)
    return r


def test_table_checks_catch_injected_errors(monkeypatch, tmp_path):
    (tmp_path / "gnome").mkdir()
    (tmp_path / "gnome" / "elemental_references.json").write_text('{"Na": -1.0, "Cl": -2.0}')
    monkeypatch.setattr(manifest, "DATA", tmp_path)
    st = _nacl()
    good = _row(st, "a1")
    good["Formation Energy Per Atom"] = (good["Corrected Energy"] - (4 * -1.0 + 4 * -2.0)) / 8
    bad = dict(good, MaterialId="b2", Composition="Na4Cl3K1", Density=good["Density"] * 2, **{"Point Group": "4/mmm"})
    df = pd.DataFrame([good, bad]).sort_values("MaterialId").reset_index(drop=True)
    monkeypatch.setitem(T.VERSIONS, "test", ("unused", T.WITHIN_1MEV))
    res, _ = T.checks("test", df)
    c = {x["id"]: x for x in res}
    assert c["G2-4"]["n_exceptions"] == 1 and c["G2-4"]["exceptions"][0]["id"] == "b2"
    assert c["G2-8"]["n_exceptions"] == 1
    assert c["G2-1"]["n_exceptions"] == 0
    assert c["G2-3"]["n_exceptions"] == 1  # K not in Elements
    assert c["G2-5"]["n_unparseable"] == 1  # K has no reference energy


def _zip_with(tmp_path, structures):
    zp = tmp_path / "by_id.zip"
    with zipfile.ZipFile(zp, "w") as z:
        for mid, st in structures.items():
            z.writestr(f"by_id/{mid}.CIF", st.to(fmt="cif"))
    return zp


def test_cif_checks_symmetry_and_short_contact(tmp_path):
    good = _nacl()
    squeezed = Structure(Lattice.cubic(5.0), ["Na", "Cl"], [[0, 0, 0], [0.12, 0, 0]])  # 0.6 A apart
    zp = _zip_with(tmp_path, {"good": good, "short": squeezed})
    C._init(str(zp))
    g = C._one("by_id/good.CIF")
    s = C._one("by_id/short.CIF")
    assert g["status"] == "ok" and g["sg_0.1"] == 225 and g["rho"] > 0.6
    assert s["rho"] < 0.6 and s["rho_pair"] in ("Na-Cl", "Cl-Na")


def test_unparseable_cif_is_reported_not_hidden(tmp_path):
    zp = tmp_path / "by_id.zip"
    with zipfile.ZipFile(zp, "w") as z:
        z.writestr("by_id/broken.CIF", "data_x\n_cell_length_a nonsense\n")
    C._init(str(zp))
    r = C._one("by_id/broken.CIF")
    assert r["status"] == "unparseable" and r["reason"]
