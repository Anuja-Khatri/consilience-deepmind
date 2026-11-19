# Running the check before a release

A maintainer can run the same checks on a candidate release before publishing it.

1. Put the candidate files where `cdm fetch` would put the public ones (for example `data/gnome/stable_materials_summary.csv`), or point `CDM_DATA` at a folder laid out the same way.
2. Run `cdm fetch --refresh` to record the candidate's hashes. Then run `cdm check gnome` (or `cdm check imobench`) and `cdm report`.
3. Read `results/REPORT.md`. Any check that is not `pass`, and any claim that is not `matches`, is listed with the IDs involved.

A GitHub Actions job can do the same on every change to a benchmark file. For IMO Bench the full check takes about a second. For example:

```yaml
- run: pip install consilience-deepmind   # or pip install -e . from a checkout
- run: CDM_DATA=./release cdm check imobench
```

The checks are deterministic: the same files always give the same results hash.

## The materials claim gate on any set of structures (any generator)

Before a "new material" claim is made, run the gate on the candidate structures. They can be a folder of CIF, POSCAR or pymatgen JSON files from any generator:

```bash
python -m cdm.materials.reference mp      # once: AMD of the Materials Project 2022-10-28 reference
python -m cdm.materials.reference dates   # once: dating evidence (provenance, GNoME's snapshot file)
cdm gate path/to/candidates --out path/to/report
```

For each structure, `gate_cards.csv` gives:

- **verdict:**
  - `mismatch(novelty)`: same structure as a dated or ICSD-linked MP entry, confirmed by StructureMatcher;
  - `not_comparable(...)`;
  - `prototype known (AMD screen)`;
  - `novel by these tests`;
- the matched MP ID and its dating tier;
- the local novelty distance (AMD L∞ to the nearest MP structure, Å);
- bond-geometry statistics (Kurlin condition 4);
- elements with no stable isotope.

`gate_summary.json` adds duplicates within the folder (AMD candidates confirmed by StructureMatcher). It carries a results hash, so the same folder always gives the same summary.

**Smoke test (19 Nov 2026).** A folder of 6 files: 4 GNoME CIFs, an exact copy of one of them, and one A-Lab target exported from MP. The gate:

- flagged LuMn₂SiC as the same structure as mp-1205785 (2016);
- found the copy as a within-folder duplicate;
- kept the two rare-earth twins apart (same geometry, different elements);
- showed that the A-Lab target MgNi(PO₃)₄ (mp-1045786) is listed in GNoME's own MP snapshot file.

**What "novel by these tests" means.** No same-composition structure and no close structure type in MP. MP's ICSD links miss many experimental reports of disordered phases (see `LIMITATIONS.md`), so this is necessary evidence for novelty, not sufficient.
