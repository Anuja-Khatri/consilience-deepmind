# Specification

What Consilience Release Check does, check by check. The expected results quoted in this file come from a pilot run while the checks were being designed (see `PREREGISTRATION.md`); the actual results are in `results/`.

## 1. The product

For a public science release, Consilience Release Check lists the claims the release makes about itself and checks each one against the release's own files. Each check gives a verdict with a receipt. It is shown on two Google DeepMind releases:

- **GNoME**, the materials dataset (`gs://gdm_materials_discovery`; files of 9 Dec 2024 and the legacy versions);
- **IMO Bench** (`google-deepmind/superhuman/imobench`): AnswerBench, ProofBench, GradingBench and LeanProofBench, current and deprecated files.

It is meant for the dataset maintainers (findings they can fix, and a check they can run before each release) and for users of the datasets (a per-material claim card for GNoME; a clean-parse check for IMO Bench).

## 2. Verdicts (closed set)

| Kind | Verdicts |
|---|---|
| Claim against files (G1, B-claims, version notes) | `matches` · `mismatch` (both values shown) · `not_comparable(<condition>)`, where the claim and the files refer to different versions, thresholds, functionals or populations, and the condition is named · `not_checkable(<reason>)`, where the released files cannot test the claim and the reason is named |
| Row or file check (G2–G4, B1–B4) | per check: `pass` (count) · `exception` (count, every exception listed with its ID and both values) · `unparseable` (count, reason) |

Rules:

- **No verdict is ever inferred from absence.** A missing column is `not_checkable(column_absent)`, never `mismatch`.
- **Every `mismatch` or `exception` that reaches the report is hand-verified** and recorded in `results/VERIFICATION_LOG.md`, which says how it was verified.

## 3. Inputs and the manifest

`inputs/MANIFEST.json` lists every input file. For each file it records:

- the URL;
- the GCS object generation and the md5 the bucket reports (for GNoME), or the git commit (for IMO Bench, resolved from raw.githubusercontent at fetch time; the commit is recorded through the `ETag`, or through a `codeload` of a pinned commit where possible);
- the size and our own SHA-256 after download;
- the retrieval date.

The fetch command refuses to run checks if a file's hash differs from the manifest, unless `--refresh` is given, in which case it writes a new manifest and the report states that the inputs changed.

**GNoME inputs:**

- current: `stable_materials_summary.csv` (generation 1733766213874196, md5 `hbB9J6jZ5rHxlfVneAGuEg==`, 151,452,777 bytes), `stable_materials_r2scan.csv`, `elemental_references.json`, `by_id.zip`, `external_data/*.csv`;
- legacy: `11_29/11_29_stable_materials_summary.csv`, `12_1_23/stable_materials_summary.csv`, `8_21_24/stable_materials_summary.csv`;
- documentation: `README.md` and `DATASET.md` from GitHub raw, and the blog post HTML.

**IMO Bench inputs:**

- `answerbench_v2.csv`, `answerbench.csv`;
- `proofbench_v2.csv`, `proofbench.csv`;
- `gradingbench.csv`;
- `lean_proof_bench_v2.csv`, `lean_proof_bench.csv`;
- `imobench/README.md`.

**Data is downloaded to `data/`, which is ignored by git.** It is never committed (GNoME is CC BY-NC).

## 4. Module G: GNoME

### G1. Claims ledger (`claims/gnome_claims.yaml`)

Each claim is recorded as:

- `id`
- `source`: URL plus a short exact quote
- `claim`: in plain words
- `test`: a function name
- `expected`
- `conditions`

The tests and their expected verdicts:

| ID | Source quote (short) | Test | Expected from the pilot |
|---|---|---|---|
| G1-01 | README: "381,000 novel stable materials" | Count on the hull (All ≤ 5e-5) per release version | `not_comparable(release_version)`: 384,938 (Nov 2023), 384,871 (Dec 2023), 349,452 (Aug 2024), 369,029 (Dec 2024). None equals ~381,000, and the definition is not documented, so the verdict also records `not reproduced` |
| G1-02 | Blog: "380,000 stable" | Same | Same |
| G1-03 | README: "total of >520,000" within 1 meV/atom | Rows with All ≤ 1e-3 | `matches` (554,054) |
| G1-04 | DATASET: "threshold of 5e-5 eV … on the convex hull" | Distribution of All for rows on the hull; the threshold value appears in the data | `matches` |
| G1-05 | DATASET: Density "in units Å^3 / atom" | Recompute g/cm³ from composition mass and Volume; compare with Volume/NSites | `mismatch`: the values are g/cm³ (max relative difference 8.2e-5); Å³/atom would be a median of 19.9, while the column's median is 8.39 |
| G1-06 | DATASET: "Decomposition Energy Per Atom Relative: distance to convex hull of all entries except for the current" | Non-null count | `mismatch`: the column is empty in 554,054 of 554,054 rows |
| G1-07 | DATASET: "Decomposition Energy Per Atom: decomposition energy relative to the downloaded Materials Project convex hull" | Equality with the "…MP" column | `not_comparable(definition)`: equal in 261,570 rows (47%); the definition that would explain the rest is not documented |
| G1-08 | DATASET: "Is Train: in training set" | Null count | `not_checkable(68,784 rows blank; meaning of blank undocumented)` |
| G1-09 | DATASET: "only one structure is needed per composition" | Composition uniqueness | `matches` |
| G1-10 | DATASET: three compressed directories for lookup | CIF count in `by_id.zip` equals the row count, and the IDs are equal sets | `matches` (554,054), confirmed in the full run |
| G1-11 | DATASET: "not all released materials remain stable" under r²SCAN | Count above the r²SCAN hull | `matches` (36,021 of 139,541 above the hull by more than 5e-5) |
| G1-12 | Version note 12/1/23: "re-introduce paper filters to remove un-physical energies; add 2 missing columns" | Diff 11/29 → 12/1 | Removals counted (67); the "Dimensionality Cheon" column is filled (it was empty on 11/29), and "Is Train" is checked |
| G1-13 | Version note 8/21/24: "adjust threshold to 1meV/atom" | Max of All in 8/21/24 ≤ 1e-3, and above 5e-5 for some rows | `matches` |
| G1-14 | DATASET: "updated this csv to ensure minimal overlap with newer versions of … OQMD and MP" | Number of 2023 IDs absent from Dec 2024 | Reported: 83,525 removed. `not_checkable(overlap)`, because the overlap targets are not released |
| G1-15 | Blog: "52,000 new layered compounds similar to graphene" | "2D" in Dimensionality Cheon | `not_comparable(population_or_definition)`: 3,706 rows labelled "2D" in the Dec 2023 stable release; the blog likely counts a different population (all 2.2 million) or definition |
| G1-16 | Blog: "2.2 million new crystals" | — | `not_checkable(only stable entries released)` |
| G1-17 | Blog: "736 … independently realized" | — | `not_checkable(no experimental-match field released)` |
| G1-18 | Blog: "528 potential lithium ion conductors" | — | `not_checkable(no conductivity field)` |
| G1-19 | Blog: "421,000 stable materials known" | Release rows plus external hull entries | `not_comparable(definition)`, with the arithmetic shown |
| G1-20 | Blog: discovery rate "over 80%" | — | `not_checkable(no candidate set released)` |

Quotes are re-read from the fetched documents at run time. If a quote is no longer present in the source, the claim is marked `source_changed`.

### G2. Table integrity: all versions, every row

| Check | Definition | Tolerance (preregistered) |
|---|---|---|
| G2-1 | NSites = number of atoms in Composition | exact |
| G2-2 | Reduced Formula = Composition reduced | equal as compositions |
| G2-3 | Elements = the set of elements in Composition | exact |
| G2-4 | Density = mass / (N_A × Volume) in g/cm³ | relative 1e-3 |
| G2-5 | Formation Energy = (Corrected Energy − Σ nᵢ E_ref,i) / N | 1e-3 eV/atom absolute |
| G2-6 | Crystal System agrees with Space Group Number | exact |
| G2-7 | Space Group symbol and number agree | exact |
| G2-8 | Point Group agrees with Space Group | exact, from the standard table |
| G2-9 | All ≥ MP+OQMD − 5e-5 ≥ MP − 1e-4 | the stated threshold |
| G2-10 | Release criterion: All ≤ 1e-3 (current and 8/21/24); All ≤ 5e-5 (2023 releases) | the stated threshold |
| G2-11 | MaterialId and Composition unique | exact |
| G2-12 | Ranges: Volume > 0; NSites ≥ 1; Bandgap ≥ 0 where present; Formation Energy within [−5, 1] eV/atom (descriptive, not a finding) | as stated |

### G3. Table against the structure file: all 554,054 CIFs

Each CIF in `by_id.zip` is parsed with pymatgen `CifParser(...).parse_structures(primitive=False)[0]` and compared with its table row:

| Check | Comparison | Tolerance |
|---|---|---|
| G3-1 | Composition | equal |
| G3-2 | Number of sites | equal |
| G3-3 | Volume | relative 1e-3, after scaling to the table's NSites |
| G3-4 | Density | relative 1e-3 |
| G3-5 | Space group, recomputed with spglib (via pymatgen) at symprec ∈ {0.01, 0.05, 0.1, 0.2}. The table is "reproduced at" the smallest tolerance that gives its number | Reported as a distribution. Rows reproduced at no tolerance are exceptions |

Parse failures are reported as `unparseable` with the reason. The run uses 4 processes, and the results are sorted by ID, so the output is deterministic.

### G4. Geometric plausibility (Kurlin et al.'s condition 4, operationalised)

- For each structure: the shortest interatomic distance d_min (periodic) and the pair of elements involved, as a ratio ρ = d_min / (r_cov(i) + r_cov(j)). Covalent radii are Cordero et al. 2008, via pymatgen `CovalentRadius`. Elements without a radius are recorded as `not_checkable`.
- **Preregistered flag: ρ < 0.60.** Descriptive counts are also given at ρ < 0.70 and ρ < 0.80.
- Every flagged structure (or the 20 most extreme, if more than 20 are flagged) is hand-inspected: is the shortest pair H–X? Are the occupancies partial? Is it a known short-bond class? Each one is recorded in the verification log. The verdict words are "shorter than X% of the covalent radii sum", never "unphysical".

### G5. The "new stable material" claim card (per entry)

| Field | Meaning |
|---|---|
| `material_id`, `composition` | from the table |
| `in_release` | which of 2023-11-29, 2023-12-01, 2024-08-21 and 2024-12-09 contain the ID |
| `e_above_hull_all`, `e_above_hull_mp`, `e_above_hull_mp_oqmd` | eV/atom, PBE, from the table |
| `on_hull_pbe` | All ≤ 5e-5 |
| `within_1mev_pbe` | All ≤ 1e-3 |
| `below_mp_hull` | "…MP" column < −5e-5 (stable relative to the Materials Project entries alone; which MP snapshot the column uses is not documented) |
| `r2scan` | `not_computed` / `on_hull` / `above_hull(x)` |
| `novelty_vs_icsd` | always `not_checkable(ICSD not openly available)` |
| `near_duplicates` | always `not_checked_here(see Widdowson et al. 2026, arXiv 2610.13885)` |
| `geometry` | `ok` or `short_contact(ρ)` from G4 |
| `table_vs_cif` | `consistent` / `exception(<check>)` from G3 |
| `card_hash` | SHA-256 of the canonical JSON of the card |

The overall claim "a new stable material in the GNoME release" is summarised per card as the set of conditions under which it holds. For example: "on the Dec-2024 PBE hull; on the r²SCAN hull" or "within 1 meV/atom under PBE; r²SCAN not computed".

**Committed output.** A summary table of counts per condition combination, plus `results/gnome/flagged_ids.csv` (exceptions only, with attribution and a CC BY-NC notice). The full ledger (554,054 cards) is written to `data/derived/` by the script and not committed.

### G6. Version diff

- Between consecutive releases: IDs added and removed; rows whose energies changed by more than 1e-4 eV/atom; columns added and removed.
- Each version note (G1-12 to G1-14) is linked to the diff numbers.

## 5. Module B: IMO Bench

| ID | Check | Definition |
|---|---|---|
| B1-1 | Strict parse | Python `csv` with the default dialect. Every row has exactly the header's number of fields. Rows that don't are listed with their field count and the first 60 characters of each field |
| B1-2 | Row counts against the README | AnswerBench 400, ProofBench 60, GradingBench 1,000, LeanProofBench 60 (the README states the first three; LeanProofBench is checked against ProofBench's 60) |
| B2-1 | IDs | Unique; match `^imo-bench-(algebra|combinatorics|geometry|number-theory)-\d{3}$`, `^PB-(Basic|Advanced)-\d{3}$` or `^GB-\d{4}$` |
| B2-2 | Required fields non-empty | per file |
| B2-3 | Category values | From a fixed set per file; the Category of AnswerBench agrees with its ID prefix |
| B2-4 | Balanced `$` delimiters and `{}` braces | in Problem and Short Answer. Descriptive. Every exception is hand-checked, because LaTeX can be legitimately unbalanced inside text |
| B3-1 | ProofBench v2 against LeanProofBench v2 | same IDs; text differs only for IDs named in the README |
| B3-2 | GradingBench Problem ID | exists in ProofBench |
| B3-3 | GradingBench problem text | equals ProofBench v1 or v2. Reports which, and counts rows where the version matters |
| B4-1 | GradingBench points and reward | Points are integers 0–7; Reward ∈ {Incorrect, Partial, Almost, Correct}; the mapping is consistent (each points value maps to exactly one reward) |
| B5-1 | AnswerBench v1→v2 | changed IDs listed (28 in the pilot); the README says "some problems"; `matches` (descriptive) |
| B5-2 | ProofBench v1→v2 | only PB-Advanced-022 differs (README: "a typo in PB-Advanced-022") |
| B5-3 | LeanProofBench v1→v2 | changed IDs listed; the README says "incorrect formalizations"; descriptive |
| B5-4 | Regressions | Rows that parse in v(n−1) but not in v(n) are `exception(regression)`. The pilot found `imo-bench-algebra-036` |

## 6. Outputs

| Path | What |
|---|---|
| `results/gnome/results.json`, `results/imobench/results.json` | every verdict, with counts, IDs and the receipts (sorted keys; no timestamps inside the hashed part) |
| `results/REPORT.md` | plain language. Leads with what holds, then the findings, then what cannot be checked, then how to reproduce |
| `results/CERTIFICATE_GNOME.md`, `results/CERTIFICATE_IMOBENCH.md` | one page each: inputs and hashes; checks run and passed; findings; not checkable; the re-run command; the hash of results.json |
| `results/VERIFICATION_LOG.md` | for every reported exception or mismatch, how it was verified by hand |
| `docs/SPEC.md`, `PREREGISTRATION.md`, `LIMITATIONS.md`, `README.md` | public-safe documents |

## 7. Commands

    pip install -e ".[dev]"
    cdm fetch [--only gnome|imobench] [--refresh]   # download to data/ and check against the manifest
    cdm check gnome    [--cif-limit N] [--workers 4]
    cdm check imobench
    cdm report                                     # writes REPORT.md and the certificates from the results JSON
    cdm all                                        # fetch, check both, report

Exit codes:

- 0: every check ran;
- 1: a check found an exception (informational);
- 2: inputs differ from the manifest;
- 64: usage error.

## 8. Engineering

- **Python 3.10 or newer.** Dependencies: pandas, numpy, pymatgen (MIT), pyyaml, requests. No non-commercial code dependencies.
- **Layout:**
  - `src/cdm/{manifest,verdicts,receipts,report,cli}.py`
  - `src/cdm/gnome/{claims,table,cif,geometry,cards,versions}.py`
  - `src/cdm/imobench/{checks,claims}.py`
  - `claims/*.yaml`
- **Tests:** small synthetic fixtures (a 20-row GNoME-like CSV and 5 CIFs written by us; tiny IMO-like CSVs including a broken-quote row) cover every check's pass and fail paths. Real data is never committed.
- **CI (GitHub Actions):** the unit tests, plus a determinism test that runs the fixture pipeline twice and compares the hashes. The full run is local; its timings and hashes are recorded in `results/RUNLOG.md`.
- **Determinism:** sort everything by ID; do not hash floats beyond 6 significant figures in summaries; keep timestamps outside the hashed results.
- **Licence:** Apache-2.0 for the code. Results that quote GNoME data carry the CC BY-NC 4.0 attribution notice. Results that quote IMO Bench carry a CC-BY attribution.

## 9. Acceptance criteria

1. A fresh clone with `cdm all` reproduces `results/*.json` byte for byte (given the same inputs).
2. Every item reported as a finding is in `VERIFICATION_LOG.md`, with an independent confirmation. Examples: the density unit is recomputed by a second method; the broken CSV row is confirmed with pandas and with a raw byte view.
3. All of G2 and G3 ran on 100% of the rows and files, or the shortfall is stated.
4. `PREREGISTRATION.md` is committed before the first full run (the git order shows this).
5. The report and certificates are written in plain language, credit the maintainers' care, and make no claims beyond the verdicts.

## 10. Build order (as built)

1. Repo skeleton, manifest and fetch, verdicts, receipts.
2. IMO Bench module: small, so it is done first and end to end.
3. GNoME G1, G2 and G6 (table and claims).
4. GNoME G3 and G4: the full CIF run (about 1 hour on 4 cores, estimated from the pilot).
5. G5 cards.
6. Report, certificates, verification log, README and limitations.
7. Clean-clone check and determinism check.

## 11. Out of scope

Near-duplicates and novelty against ICSD (Kurlin et al.); DFT; the AlphaEvolve exact re-check (the candidate next module); Lean; Co-Scientist; Aletheia.
