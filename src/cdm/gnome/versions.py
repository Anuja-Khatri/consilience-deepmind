"""G6: what changed between consecutive GNoME releases."""
from __future__ import annotations

from . import table as T


def diff(versions: dict) -> list:
    labels = list(T.VERSIONS)
    out = []
    for a, b in zip(labels, labels[1:]):
        A, B = versions[a], versions[b]
        ia, ib = set(A["MaterialId"]), set(B["MaterialId"])
        both = sorted(ia & ib)
        x = A.set_index("MaterialId").loc[both]
        y = B.set_index("MaterialId").loc[both]
        epa_a = x["Corrected Energy"] / x["NSites"]
        epa_b = y["Corrected Energy"] / y["NSites"]
        changed_e = int(((epa_a - epa_b).abs() > 1e-4).sum())
        changed_comp = int((x["Composition"] != y["Composition"]).sum())
        changed_sg = int((x["Space Group Number"] != y["Space Group Number"]).sum())
        cols_a = [c for c in A.columns if not c.startswith("_")]
        cols_b = [c for c in B.columns if not c.startswith("_")]
        out.append({"from": a, "to": b, "rows_from": len(A), "rows_to": len(B),
                    "added": len(ib - ia), "removed": len(ia - ib), "kept": len(both),
                    "kept_energy_per_atom_changed_gt_1e-4": changed_e,
                    "kept_composition_changed": changed_comp, "kept_space_group_changed": changed_sg,
                    "columns_added": [c for c in cols_b if c not in cols_a],
                    "columns_removed": [c for c in cols_a if c not in cols_b]})
    return out
