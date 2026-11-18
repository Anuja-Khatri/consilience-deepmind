# Preregistration

Written and committed **before the first full run** of any check over the complete GNoME files or the IMO Bench files. The git history shows the order.

## Disclosure: what was looked at before this was written

To decide what to build, a pilot was run on 18 November 2026. It covered:

- table-level checks on all rows of the current GNoME `stable_materials_summary.csv`;
- a 3,000-structure random sample (seed 7) of `by_id.zip`;
- row counts of the legacy GNoME summaries;
- a parse of the IMO Bench CSV files.

Its observations shaped which checks exist. They are listed in `docs/SPEC.md` as the *expected* results. The full runs below are the test of those expectations, and they also cover what the pilot did not: every CIF, every version, every check.

## Fixed in advance

**Inputs.** The files listed in `inputs/MANIFEST.json`, pinned by GCS generation and md5, or by commit, plus our own SHA-256.

**GNoME thresholds:**

| Use | Threshold or tolerance |
|---|---|
| On the hull | Decomposition Energy Per Atom All ≤ 5e-5 eV/atom (DeepMind's stated threshold) |
| Within 1 meV/atom | All ≤ 1e-3 eV/atom |
| Below the Materials Project 2021 hull | "…MP" < −5e-5 eV/atom |
| Hull-column ordering | All ≥ MP+OQMD − 5e-5 and MP+OQMD ≥ MP − 1e-4 |
| Density (g/cm³) and volume | relative tolerance 1e-3 |
| Formation energy recomputation | absolute tolerance 1e-3 eV/atom |
| Space group | reproduced if spglib (via pymatgen) gives the table's number at any symprec in {0.01, 0.05, 0.1, 0.2}. The smallest such tolerance is recorded. Not reproduced at any of them = exception |
| Geometry flag | ρ = d_min / (r_cov,i + r_cov,j) < 0.60, with Cordero 2008 covalent radii as provided by pymatgen. Counts at < 0.70 and < 0.80 are descriptive only |
| r²SCAN "above hull" | the r²SCAN file's All > 5e-5 eV/atom |

**IMO Bench rules:**

- strict parse with Python's `csv` module, default dialect;
- expected counts: 400 / 60 / 1,000 / 60;
- ID patterns, required fields, the category set, and the points-to-reward mapping (0 → Incorrect; 1–3 → Partial; 4–6 → Almost; 7 → Correct; each points value mapping to exactly one reward is what is tested; the observed mapping is reported);
- regressions = rows that parse in the deprecated file but not in the current one.

**Verdict rule.** A result is reported as a finding only after the check in `results/VERIFICATION_LOG.md` confirms it by a second, independent method or by reading the raw bytes.

**What counts as success.** Any result, including all checks passing. The report leads with what holds.

**What is not done here:** near-duplicate and novelty analysis against ICSD (see Widdowson, Kurlina, Anosova and Kurlin, arXiv 2610.13885), DFT recomputation, any judgement of scientific merit.

## Correction after the run (19 November 2026)

- The label "Below the Materials Project 2021 hull" was an assumption. The documentation does not say which Materials Project snapshot the "…MP" column uses. The label is now "below the Materials Project hull ('…MP' column)". The rule itself (< −5e-5 eV/atom) is unchanged.
- Additional symprec values tried for the point-group question are exploratory and are reported as such in the verification log.
