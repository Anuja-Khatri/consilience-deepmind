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

## Addendum v2.1 for M3 (19 November 2026), before any M3 result is computed

**What changed in the plan, and why.** Only 4 of the 68 problem pages (2, 3, 5, 11) carry a bounds table, so the page-table rule in SPEC_V2 AE-2 can test only those 4 labels. The labels in `status.json` (last changed 13 Nov 2025) are claims about the paper's results. So the paper itself is added as evidence: the arXiv source of Georgiev, Gómez-Serrano, Tao and Wagner, *Mathematical exploration and discovery at scale* (arXiv 2511.02864, source retrieved 19 Nov 2026, pinned by SHA-256). Every problem in the paper carries a `\problemURL` pointing to its page. All 67 were checked to point at the page with the same problem (titles compared).

**Seen before this was written:**

- the page tables on pages 2 and 3;
- the paper's text for problems 2 and 3 (π/2 = 1.57079… in the paper, against 1.57059 on the page);
- the list of notebooks and their imports.

No status-label comparison has been computed.

**AE-2b (status label against the paper).**

- **Transcription.** For each problem, its paper segment (from its `\problemURL` to the next one) is transcribed into `claims/alphaevolve_paper_evidence.yaml`. The transcription records:
  - the quantity and which direction is better;
  - AlphaEvolve's value(s);
  - the best prior value stated in the paper;
  - later results mentioned;
  - a known optimum, if stated;
  - a one-word summary of what the paper says (`improved` / `matched` / `matched_known_optimal` / `worse` / `no_numeric_comparison`).

  Every value carries a verbatim quote. The transcription is done **blind to `status.json`**.
- **Quote check.** A run fails if any quote is not found in the pinned source (whitespace-normalised).
- **Rules:**
  - `world_record` holds if AlphaEvolve's best is strictly better than the prior best and no later result (paper, or page table) is strictly better;
  - `former_record` holds if it was strictly better and a later result is strictly better;
  - `worse_than_record` holds if AlphaEvolve's best is strictly worse than the prior best or a known optimum;
  - `matched_optimal` holds if AlphaEvolve's value equals a value the paper states is optimal or proved best possible.

  "Equal" uses the precision of the less precise number as written. Where the paper gives no comparable numbers, the verdict is `not_comparable(no numeric comparison in the paper)`, and the paper's own words are recorded.
- **Review.** Every `mismatch` is re-read by hand against the full paper and the page before it is reported.

**AE-6 (notebooks).**

- **Runs.** All code cells of each notebook run in order, in one fresh Python subprocess per notebook. Shell and magic lines (`!`, `%`) are skipped. There is no network (proxy variables removed), the working directory is a temporary copy of the notebook's folder, `MPLBACKEND=Agg` is set, and the timeout is 900 s.
- **On timeout.** Output printed before the timeout is kept, and the run is recorded as timed out.
- **Search functions.** They are defined, not called, unless a cell calls them; a cell that calls a long search will hit the timeout and is reported as such.
- **What is compared.** Printed numbers on lines containing a score-like word (score, bound, discrepancy, ratio, value, C =, density, volume, radius/radii, constant, merit) are compared with AlphaEvolve's values from the paper transcription, at the precision shown. Which printed value corresponds to which claim is decided by a recorded mapping (`claims/alphaevolve_notebook_map.yaml`), written after seeing the outputs and disclosed as such. A notebook whose run prints no such value is `not_checkable(no labelled score printed)`.

## Addendum v2.2 for M1 v2 (19 November 2026), before any MG result is computed

**Seen before this was written:**

- the schema of the MP 2022-10-28 summary and provenance records;
- AMD timings on 200 GNoME CIFs;
- the sanity checks of our AMD implementation (supercell and primitive-cell invariance on NaCl);
- Widdowson et al. 2026's Tables 5–6.

Those tables use their own chain of invariants (RMS on ADA[100], EMD on PDA[100] and on isosets), a different metric from our AMD L∞. So our duplicate counts are an **independent measurement of the same question**, compared with theirs in kind, not number for number.

**Method details fixed now:**

- **Reference set.** All MP 2022-10-28 summary entries, deprecated ones included, each flagged. The "created" date is `created_at` from the provenance collection.
- **Same structure (MG-2):**
  - candidates are MP entries with the **same reduced formula** and AMD L∞ ≤ 0.1 Å;
  - every candidate pair is tested with StructureMatcher (pymatgen defaults);
  - a GNoME entry is "same structure known" if any candidate matches;
  - every pair behind a `mismatch(novelty)` verdict is confirmed by StructureMatcher, so no AMD-only result is called a conflict.
- **Known prototype (MG-2), screen then sample:**
  - The screen uses AMD divided by (V/n)^(1/3) (dimensionless, scale-invariant), the L∞ distance to the nearest MP entry of a different reduced formula, with threshold 0.01.
  - Because AMD is not a complete invariant, a random sample of 2,000 screened pairs (seed 7) is tested with StructureMatcher (species ignored via `FrameworkComparator`, scaling allowed). The agreement rate is reported.
  - The class is reported as "prototype by AMD screen", with that agreement rate.
- **Local novelty distance.** The L∞ distance from a structure's AMD to the nearest MP AMD (any chemistry). It is found exactly by a 5-coordinate k-d tree lower bound followed by full-vector refinement.
- **Duplicates (MG-1):**
  - pairs within δ by AMD L∞, found the same way;
  - groups = connected components;
  - at δ = 0.01 every pair is tested with StructureMatcher, both with species and with species ignored;
  - counts are given for the current release (554,054) and for the 2023 release (the 29 Nov 2023 summary, 384,938 IDs, with structures taken from the current CIFs where the ID still exists; IDs that were later removed are counted as missing, not guessed).
- **A-Lab (MG-6).** The 57 target IDs from the supplementary file. Each is looked up in MP 2022-10-28 (theoretical flag, ICSD IDs, created date). Its nearest ICSD-linked MP entries are found by AMD (same formula and any formula).

## Addendum v2.3 for M1 v2 (19 November 2026): dating MP matches, before any MG result is computed

**Found while building the reference.**

- The 2022-10-28 provenance collection gives `created_at` for only 78,694 of 158,435 MP entries.
- The 2025-09-25 provenance covers 154,125, but gives a 2024 date for 77,792 materials that already exist in the 2022 build. So its dates are reliable only when they fall on or before the 2022 build date.

**Dating rule (replaces "created before 2021-03-31", which could not be applied to half the entries).** A same-structure match is dated by the first of the following that applies:

1. **In GNoME's own MP snapshot file** (`external_data/mp_snapshot_summary.csv`, 31,844 stable MP entries shipped with the release): `mismatch(novelty: in the release's own MP snapshot)`.
2. A creation date before 2021-03-31 from the 2022 provenance, or from the 2025 provenance when that date is before 2022-10-28: `mismatch(novelty: in MP before the snapshot)`.
3. Linked to ICSD in MP (experimentally reported), date unknown: `mismatch(novelty: experimentally reported structure)`. This is reported separately from 1–2, because it tests "new to science", not "new relative to GNoME's snapshot".
4. Otherwise: `not_comparable(no creation date before the snapshot)`.

**A second claim is added.** GNoME's `DATASET.md` says the current CSV was "updated ... to ensure minimal overlap with newer versions of external datasets such as OQMD and MP, based on snapshots in June 2024". Every same-structure match against MP 2022-10-28 (a subset of MP as of June 2024) is counted against this. The verdict is `not_comparable(no threshold for "minimal")`, and the count is reported.

## Addendum v2.4 for MG-1 (19 November 2026), compute-bound, before any MG result is computed

**Measured before this was written:**

- GNoME pairs with AMD L∞ ≤ 0.001 Å: 2,149.
- GNoME pairs with AMD L∞ ≤ 0.01 Å: 996,539. Testing every one with StructureMatcher, twice, is about 2 million fits and many hours, so v2.2's "every pair at δ = 0.01" is replaced:
  - every pair at δ = **0.001** is tested (with species, and species ignored);
  - at δ = 0.01, a random sample of **2,000 pairs** (seed 7) is tested, and the confirmation rate is reported with a 95% Wilson interval.
- At δ = 0.05 and 0.1, the number of pairs is first estimated from 2,000 random query points. If the estimate exceeds 30 million, the δ is reported as "not computed (estimated N pairs)".

**Also measured.** Only 20 GNoME entries share a reduced formula with any MP 2022-10-28 entry. This is consistent with DATASET.md's statement that the release was de-overlapped against MP. So MG-2's same-structure test can find at most a handful of conflicts, and the informative novelty measure is the prototype screen and the local novelty distance.
