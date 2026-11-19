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

---

# Preregistration v2 (19 November 2026): the full scope

Written and committed **before** any full run of modules M1 v2, M3 or M4. Definitions are in `docs/SPEC_V2.md`.

**Disclosure of what was seen before this was written.**

- Formal Conjectures: counts of attribute patterns across the repository. The Erdős database: counts of status values.
- AlphaEvolve: one page (problem 2) was read while deciding the checks. It showed "π/2 = 1.57059" and a later non-AlphaEvolve bound below AlphaEvolve's in a table that `status.json` lists as "world_record".
- Materials Project: the schema of one summary file and one provenance file.
- No novelty, duplicate or bond-geometry numbers have been computed.

**Fixed in advance:**

| Item | Value |
|---|---|
| Erdős status mapping | solved-like = {proved, disproved, solved, + "(Lean)"}; open-like = {open, open (Lean)}; other = {falsifiable, decidable, verifiable, not provable, not disprovable, independent} → not comparable |
| Erdős main statement | the declaration named `erdos_N`; else all `erdos_N…` research declarations (mixed → not comparable) |
| AlphaEvolve status rules | as in SPEC_V2 AE-2. The tolerance for "equal" bounds is the precision of the less precise of the two numbers as written |
| AlphaEvolve arithmetic | the stated decimal must equal the exact value rounded or truncated to the digits shown |
| AlphaEvolve notebook runs | timeout 900 s per notebook, CPU only, no network |
| AMD | order k = 100; L∞ metric; duplicate thresholds δ ∈ {0.001, 0.01, 0.05, 0.1} Å; confirmation at δ = 0.01 with StructureMatcher (pymatgen defaults: ltol 0.2, stol 0.3, angle_tol 5) |
| Novelty | reference = MP 2022-10-28 summary. Snapshot date for GNoME candidates: 2021-03-31. A same-structure match created before then = mismatch; after = not comparable |
| Bond geometry | pairs within 1.25 × covalent sum; flags: minimum ratio < 0.60, or > 25% of bonds deviating by > 0.30 |
| Radioactive | Tc, Pm, and Z ≥ 84 |
| Verification | every reported finding is confirmed a second way (`results/VERIFICATION_LOG.md`) |

## Deviation after the M4 run (19 November 2026)

- **FC-5 fallback.** When a file has no declaration named `erdos_N`, the preregistered rule used all `erdos_N…` research declarations. Hand review showed that all 9 of its flags were variants or partial results, not the problem's main question. Those flags are kept in `results/formal_conjectures/results.json` with the review class `withdrawn_rule_artifact`, but they do not count towards claim FC-C1. **FC-6** now reads only the main statement, as its definition in `docs/SPEC_V2.md` says.
- **Parser fix.** An attribute block followed by a same-line `--` comment was skipped. Found by the second method; 3 declarations were affected. Fixed before the results were written.
