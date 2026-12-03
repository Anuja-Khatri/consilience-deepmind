# Consilience Release Check: DeepMind science releases

Every claim each release makes about itself, checked against the release's own files. Verdicts come from deterministic code; every input is pinned by hash; each finding below was checked again by hand or by a second method (`results/VERIFICATION_LOG.md`).

Both releases are carefully made. Most checks pass, and that is the main result. The findings are small: documentation that disagrees with the files, a broken CSV row, and unstated tolerances. They are listed so the maintainers can fix them, not as criticism.

## The findings in plain words

Each item below was confirmed a second way (`VERIFICATION_LOG.md`). Within each module they are ordered by how useful a fix would be.

### Materials claim gate (GNoME with the Materials Project and the A-Lab)

1. **The GNoME blog's A-Lab sentence predates the A-Lab paper's correction.** The blog says the A-Lab "successfully synthesized more than 41 new materials". The paper's Author Correction (19 Jan 2026) reports 36 of 40 reported successes, and says "novel" meant new to the prediction platform, not to science. The A-Lab's own supplementary literature table lists prior reports for 33 of the 35 targets marked as made. (AL-C1; the article page's link-preview metadata also still says 41 of 58, AL-C2, a publisher item)
2. **De-overlap with the Materials Project holds, with three exceptions.**
   - Only 20 of 554,054 entries share a reduced formula with any MP 2022 entry, consistent with DATASET.md's statement.
   - Three are the same structure as MP entries created in 2016: LuMn₂SiC, LuFe₂SiC and LuMnB₄; the last MP entry is now deprecated.

   (MG-2, MG-C1, MG-C2)
3. **Identical geometry across different elements.** 600 groups (1,301 entries) have interatomic distances identical to 1e-5 Å although their compositions differ, mostly rare-earth substitutions. Widdowson et al. (2026) report the same scale with different invariants: 613 groups and 1,328 entries at their tightest geometric threshold. No two entries are the same material (no species-preserving match at any threshold tested). The open question is only whether those geometries were relaxed individually. (MG-1)
4. **For information:**
   - about a third of the entries (196,129) share a structure type with a known MP compound of different chemistry (screen confirmed in 94% of a sample);
   - 14.7% contain an element with no stable isotope;
   - the bond-geometry screen flags only the 22 Ce–Mn/Fe contacts below and 3 actinyl compounds whose short Np=O / Pu=O bonds are real chemistry.

   (MG-2, MG-3, MG-4)

### AlphaEvolve problem repository

1. **Six status labels disagree with the evidence beside them.** `status.json` was last changed on 13 Nov 2025.
   - Problems 2 and 5 say `world_record`, but each page's own table now lists a better 2026 bound by others.
   - Problems 3 and 36 say `former_record`, but the paper reports later AlphaEvolve results that go past the outside improvements (3: C ≥ 0.961, which the page table omits).
   - Problems 19 and 63 say `matched_optimal` where the paper describes a conjectured optimum or a match within 1.5%.

   (AE-2a, AE-2b)
2. **Shipped constructions that differ from the paper.**
   - Tammes, N = 50, 100 and 200: the shipped configurations score below the paper's table, e.g. 0.25816 vs 0.26082 for N = 200.
   - The 2-D Kakeya parallelograms for n = 16 and 32 have larger union area than Keich's construction, against the paper's "better union area".

   Both were recomputed independently. (AE-6)
3. **Unlinked draft notebooks whose own checks contradict their comments** (they may be work in progress):
   - the "evolved" Erdős-discrepancy sequence has discrepancy 67, not 2 (its longest valid prefix is 8);
   - both Furstenberg–Sárközy "optimal" subsets fail the notebook's check;
   - the 10-squares layout overlaps;
   - the "beat the average" measure scores 0.282, not ≥ 0.389.

   Two block-stacking notebooks print a failing check only because the check scores the initial program; their evolved code is correct. (AE-6)
4. **Small fixes:**
   - "π/2 = 1.57059" on page 2 (π/2 = 1.5708);
   - a misnested table row;
   - a duplicate page 68;
   - 7 code cells that cannot run in any Python (a missing operator, a missing `def`, unterminated strings, `Tuple`/`Any` from `collections.abc`);
   - two notebook headings with the wrong problem number.

   (AE-3, AE-5, AE-1, AE-6a, AE-7)

**Holds:**

- every repository link resolves;
- 15 notebooks reproduce the paper's values (minimum overlap, autocorrelation bounds, kissing number 593, sum-difference exponents, spherical designs, packings, Heilbronn areas and more).

### Formal Conjectures

1. **24 Lean proofs recorded in the public Erdős database are not linked as `formal_proof`** on the main statement. These are candidates to add. (FC-6)
2. **43 status disagreements with the Erdős database, read one by one:**
   - 38 files record a resolution with its source (mostly from 2026), while the database still says open (the database's latest status update in this snapshot is 11 Oct 2026, just after erdosproblems.com stopped displaying statuses on 6 Oct 2026);
   - 5 tag a narrower statement, and say so;
   - 1 is a difference in what counts as solved.

   These are disagreements between two sources, for both maintainers. (FC-5, FC-C1)

**Holds:** all attribute rules, AMS codes, `formal_proof` URLs and Palomar links, and header links, over 8,814 declarations.

### GNoME (files of 9 Dec 2024)

1. **A column lost its values in the latest update.** "Decomposition Energy Per Atom Relative" was filled in all 529,803 rows of the August 2024 release. It is empty in all 554,054 rows of the December 2024 release. The documentation still describes it. (G1-06)
2. **The density unit is documented wrongly.** DATASET.md says Å³/atom; the values are g/cm³ and are correct. (G1-05)
3. **Two "Materials Project" columns disagree, and the documentation doesn't say why.** "Decomposition Energy Per Atom" and "…MP" are both described as relative to the Materials Project hull. They agree in 47% of rows. (G1-07)
4. **Point Group sometimes doesn't match Space Group.** In 288 rows the listed Point Group is a lower-symmetry group than the listed Space Group implies. For 208 of them, the structure file gives the listed point group at a tighter symmetry tolerance, which suggests the two columns were computed with different tolerances. For 80 it is unexplained. The tolerance itself is not documented. Every listed Space Group is reproduced at symprec 0.1 or tighter. (G2-8, G3-5, G3-6)
5. **22 structures share an unusually short Ce–Mn or Ce–Fe contact** (2.06–2.12 Å, just under 60% of the covalent radii sum). This is a coarse screen, so it is offered for a materials scientist to look at, not as a verdict. (G4-1)
6. **The headline numbers belong to the original release.** "381,000" (README) and "380,000" (blog) cannot be reproduced from any released file. The files give 384,938, 384,871, 349,452 and 369,029 entries on the hull across the four releases. This follows from the documented 2024 updates. (G1-01, G1-02)
7. **Blog figures the released files cannot reproduce:** the "52,000 layered compounds" (the stable set has 3,706–4,193 entries labelled 2D) and the "421,000 known stable materials". Both likely refer to populations or definitions that are not released. (G1-15, G1-19)

**Everything else holds,** checked on every row and every one of the 554,054 structure files:

- compositions, site counts, volumes, recomputed density and formation energy;
- the symmetry bookkeeping;
- the three hull columns;
- the 1 meV/atom release criterion;
- unique compositions;
- the structure files matching the table;
- the documented version notes;
- the r²SCAN caveat.

### IMO Bench

1. **One AnswerBench v2 row does not parse.** `imo-bench-algebra-036` is missing a closing quote, so CSV readers take its answer to be "Algebra". It parsed correctly in v1, so the break came with the v2 update. (B1-1, B5-4)
2. **Three small LaTeX slips:** unclosed `$` in the answers of `imo-bench-geometry-096` and `imo-bench-algebra-097`, and `\{…}` instead of `\{…\}` in `imo-bench-combinatorics-004`. (B2-4)
3. **GradingBench uses the ProofBench v1 problem text,** including the PB-Advanced-022 typo that v2 fixed (30 rows). This may be intended; the README doesn't say. (B-C8)
4. **For information:** the clarified wording of PB-Basic-028 and PB-Advanced-010 is in LeanProofBench v2 only. ProofBench v2 keeps the original wording. (B-C7)

**Everything else holds:**

- row counts;
- IDs;
- required fields;
- categories;
- the points-to-reward mapping;
- the ProofBench/LeanProofBench cross-check;
- the version changes the README describes.

---

# The full results

## IMO Bench (`google-deepmind/superhuman/imobench`)

**27 of 31 checks pass with no exception** across the seven files (four current, three deprecated). Row counts, ID formats, required fields, the GradingBench points-to-reward mapping and the documented version changes all hold.

### Findings

- **B1-1:answerbench_v2** (verified): answerbench_v2: every row has the header's 6 fields (Python csv, default dialect). Exceptions: `imo-bench-algebra-036`.
- **B2-3:answerbench_v2** (verified): AnswerBench v2: Category is one of the four and agrees with the ID prefix. Exceptions: `imo-bench-algebra-036`.
- **B2-4:answerbench_v2** (verified): answerbench_v2: $ and braces balanced in Problem and Short Answer (descriptive; each exception read by hand). Exceptions: `imo-bench-algebra-097`; `imo-bench-combinatorics-004`; `imo-bench-geometry-096`.
- **B5-4** (verified): Regressions: rows that parse in the deprecated file but not in the current one. Exceptions: `imo-bench-algebra-036`.
- **B-C8** (verified, not_comparable): GradingBench text equals ProofBench v1 in 1000 of 1000 rows and v2 in 970. For 30 rows (PB-Advanced-022) the two versions differ, so the version matters; the README does not say which version GradingBench uses.

### The README's claims

| Claim | Quote | Verdict | What the files show |
|---|---|---|---|
| B-C1 | "400 challenging short-answer problems" | **matches** | answerbench_v2.csv has 400 data rows by line count of the CSV reader; 399 of them parse into the header's fields |
| B-C2 | "60 proof-based problems" | **matches** | proofbench_v2.csv has 60 rows |
| B-C3 | "1000 human gradings" | **matches** | gradingbench.csv has 1000 rows |
| B-C4 | "to fix a typo in PB-Advanced-022" | **matches** | IDs whose fields differ between proofbench.csv and proofbench_v2.csv: ['PB-Advanced-022'] |
| B-C5 | "to fix some problems that had ambiguous problem statements or incorrect answers" | **matches** | 28 IDs changed, 0 removed, 0 added; 1 could not be compared because the row does not parse in one version (imo-bench-algebra-036; see B1-1 and B5-4) |
| B-C6 | "to fix incorrect formalizations" | **matches** | 4 IDs changed between lean_proof_bench.csv and v2 |
| B-C7 | "have updated their problem descriptions accordingly in the new CSV file" | **matches** | Updated in lean_proof_bench_v2.csv: ['PB-Basic-028', 'PB-Advanced-010']. Changed in proofbench_v2.csv: neither. So ProofBench v2 still carries the original wording of these two problems; only LeanProofBench v2 has the updated wording (the README calls the original readable enough for humans). |
| B-C8 | "IMO-GradingBench: A dataset of 1000 human gradings" | **not_comparable (proofbench_version_not_stated)** | GradingBench text equals ProofBench v1 in 1000 of 1000 rows and v2 in 970. For 30 rows (PB-Advanced-022) the two versions differ, so the version matters; the README does not say which version GradingBench uses. |

### Every check

| Check | What | Checked | Exceptions |
|---|---|---|---|
| B1-1:answerbench_v1 | answerbench_v1: every row has the header's 6 fields (Python csv, default dialect) | 400 | 0 |
| B1-1:answerbench_v2 | answerbench_v2: every row has the header's 6 fields (Python csv, default dialect) | 400 | 1 |
| B1-1:gradingbench | gradingbench: every row has the header's 9 fields (Python csv, default dialect) | 1,000 | 0 |
| B1-1:leanproofbench_v1 | leanproofbench_v1: every row has the header's 9 fields (Python csv, default dialect) | 60 | 0 |
| B1-1:leanproofbench_v2 | leanproofbench_v2: every row has the header's 9 fields (Python csv, default dialect) | 60 | 0 |
| B1-1:proofbench_v1 | proofbench_v1: every row has the header's 8 fields (Python csv, default dialect) | 60 | 0 |
| B1-1:proofbench_v2 | proofbench_v2: every row has the header's 8 fields (Python csv, default dialect) | 60 | 0 |
| B1-2 | Row counts: AnswerBench 400, ProofBench 60, GradingBench 1000, LeanProofBench 60 | 4 | 0 |
| B2-1:answerbench_v1 | answerbench_v1: IDs unique and well formed | 400 | 0 |
| B2-2:answerbench_v1 | answerbench_v1: required fields non-empty | 400 | 0 |
| B2-1:answerbench_v2 | answerbench_v2: IDs unique and well formed | 400 | 0 |
| B2-2:answerbench_v2 | answerbench_v2: required fields non-empty | 400 | 0 |
| B2-1:gradingbench | gradingbench: IDs unique and well formed | 1,000 | 0 |
| B2-2:gradingbench | gradingbench: required fields non-empty | 1,000 | 0 |
| B2-1:leanproofbench_v1 | leanproofbench_v1: IDs unique and well formed | 60 | 0 |
| B2-2:leanproofbench_v1 | leanproofbench_v1: required fields non-empty | 60 | 0 |
| B2-1:leanproofbench_v2 | leanproofbench_v2: IDs unique and well formed | 60 | 0 |
| B2-2:leanproofbench_v2 | leanproofbench_v2: required fields non-empty | 60 | 0 |
| B2-1:proofbench_v1 | proofbench_v1: IDs unique and well formed | 60 | 0 |
| B2-2:proofbench_v1 | proofbench_v1: required fields non-empty | 60 | 0 |
| B2-1:proofbench_v2 | proofbench_v2: IDs unique and well formed | 60 | 0 |
| B2-2:proofbench_v2 | proofbench_v2: required fields non-empty | 60 | 0 |
| B2-3:answerbench_v2 | AnswerBench v2: Category is one of the four and agrees with the ID prefix | 400 | 1 |
| B2-4:answerbench_v2 | answerbench_v2: $ and braces balanced in Problem and Short Answer (descriptive; each exception read by hand) | 400 | 3 |
| B2-4:proofbench_v2 | proofbench_v2: $ and braces balanced in Problem and Short Answer (descriptive; each exception read by hand) | 60 | 0 |
| B2-4:leanproofbench_v2 | leanproofbench_v2: $ and braces balanced in Problem and Short Answer (descriptive; each exception read by hand) | 60 | 0 |
| B3-1 | ProofBench v2 vs LeanProofBench v2: same IDs; shared fields differ only for IDs the README names | 60 | 0 |
| B3-2 | Every GradingBench Problem ID exists in ProofBench | 1,000 | 0 |
| B3-3 | GradingBench problem text equals ProofBench v1 or v2 | 1,000 | 0 |
| B4-1 | GradingBench: points are integers 0-7 and each points value maps to exactly one reward | 1,000 | 0 |
| B5-4 | Regressions: rows that parse in the deprecated file but not in the current one | 520 | 1 |

## GNoME (`google-deepmind/materials_discovery`, files of 9 Dec 2024)

*Derived from the GNoME dataset (Merchant et al., Nature 2023; google-deepmind/materials_discovery), used under CC BY-NC 4.0. Non-commercial use only.*

**The current release is internally consistent.** 11 of 12 table checks pass on all 554,054 rows, and 6 of 7 checks of the structure files against the table pass on all 554,054 files. Recomputed density and formation energy match the table; compositions, site counts, volumes and the hull columns agree; every row meets the release criterion.

### Findings (current release)

- **G2-8** (verified): Point Group is the point group of the listed Space Group: 288 exception(s). 
- **G4-1** (verified): Shortest interatomic distance at least 0.6 of the covalent radii sum (Cordero 2008), including each atom's own periodic image: 22 exception(s). rho below 0.70: 2295; below 0.80: 36566 (descriptive); median rho 0.869
- **G1-01** (verified, not_comparable): Entries on the PBE hull (All <= 5e-5 eV/atom) per release: 2023-11-29: 384,938; 2023-12-01: 384,871; 2024-08-21: 349,452; 2024-12-09: 369,029. None of the four releases gives about 381,000 or 380,000. The figure may count a population or apply a filter not described in the release, and the current files hold a different number after the documented 2024 updates.
- **G1-02** (verified, not_comparable): Entries on the PBE hull (All <= 5e-5 eV/atom) per release: 2023-11-29: 384,938; 2023-12-01: 384,871; 2024-08-21: 349,452; 2024-12-09: 369,029. None of the four releases gives about 381,000 or 380,000. The figure may count a population or apply a filter not described in the release, and the current files hold a different number after the documented 2024 updates.
- **G1-05** (verified, mismatch): The Density values equal mass / volume in g/cm3 (largest relative difference over 554,054 rows: 8.2e-05). In Å^3 per atom the column would have a median of 19.91; its median is 8.39. The values are right; the documented unit is not.
- **G1-06** (verified, mismatch): The column is present but holds a value in 0 of 554,054 rows of the current release. Non-empty rows per release: {'2023-11-29': 0, '2023-12-01': 0, '2024-08-21': 529803, '2024-12-09': 0}. It was filled in the 2024-08-21 release and is empty in the current one, so the values appear to have been lost in the 9 Dec 2024 update.
- **G1-07** (verified, not_comparable): 'Decomposition Energy Per Atom' equals the '...MP' column (also documented as relative to Materials Project) in 261,570 of 554,054 rows; equals 'All' in 1,556 and 'MP OQMD' in 22,879. The two columns differ in the remaining rows; the documentation does not say which Materials Project hull each uses.
- **G1-15** (verified, not_comparable): Entries labelled '2D' in the released Dimensionality Cheon column, per release: {'2023-11-29': None, '2023-12-01': 3706, '2024-08-21': 4193, '2024-12-09': 4069}. The 52,000 likely counts a different population (for example all 2.2 million predictions) or a different definition of 'layered'; the released stable set does not reproduce it.
- **G1-19** (verified, not_comparable): 421,000 would be the GNoME additions plus the previously known stable set (the blog gives 48,000). With the Dec 2023 release's 384,871 on-hull entries, 48,000 + 384,871 = 432,871. The previously known set is not released in a form that reproduces the 48,000, so the total cannot be rebuilt exactly.

### What the release says about itself, checked

| Claim | Quote | Verdict | What the files show |
|---|---|---|---|
| G1-01 | "381,000 novel stable materials" | **not_comparable (release_version_and_undocumented_definition)** | Entries on the PBE hull (All <= 5e-5 eV/atom) per release: 2023-11-29: 384,938; 2023-12-01: 384,871; 2024-08-21: 349,452; 2024-12-09: 369,029. None of the four releases gives about 381,000 or 380,000. The figure may count a population or apply a filter not described in the release, and the current files hold a different number after the documented 2024 updates. |
| G1-02 | "380,000 are the most stable" | **not_comparable (release_version_and_undocumented_definition)** | Entries on the PBE hull (All <= 5e-5 eV/atom) per release: 2023-11-29: 384,938; 2023-12-01: 384,871; 2024-08-21: 349,452; 2024-12-09: 369,029. None of the four releases gives about 381,000 or 380,000. The figure may count a population or apply a filter not described in the release, and the current files hold a different number after the documented 2024 updates. |
| G1-03 | "for a total of >520,000 materials" | **matches** | 554,054 rows of the current release have All <= 1e-3 eV/atom. |
| G1-04 | "we use a threshold of 5e-5 eV as the threshold for determining" | **matches** | On-hull rows (All <= 5e-5) number 369,029; their largest All is 0 eV/atom. 30,508 rows lie between 5e-5 and 1e-4. |
| G1-05 | "**Density:** density in units Å^3 / atom" | **mismatch** | The Density values equal mass / volume in g/cm3 (largest relative difference over 554,054 rows: 8.2e-05). In Å^3 per atom the column would have a median of 19.91; its median is 8.39. The values are right; the documented unit is not. |
| G1-06 | "**Decomposition Energy Per Atom Relative:** distance to convex hull of all" | **mismatch** | The column is present but holds a value in 0 of 554,054 rows of the current release. Non-empty rows per release: {'2023-11-29': 0, '2023-12-01': 0, '2024-08-21': 529803, '2024-12-09': 0}. It was filled in the 2024-08-21 release and is empty in the current one, so the values appear to have been lost in the 9 Dec 2024 update. |
| G1-07 | "**Decomposition Energy Per Atom:** decomposition energy relative to the" | **not_comparable (which_materials_project_hull_not_documented)** | 'Decomposition Energy Per Atom' equals the '...MP' column (also documented as relative to Materials Project) in 261,570 of 554,054 rows; equals 'All' in 1,556 and 'MP OQMD' in 22,879. The two columns differ in the remaining rows; the documentation does not say which Materials Project hull each uses. |
| G1-08 | "**Is Train:** in training set for associated machine learning models" | **not_checkable (training_sets_not_released_and_blank_undocumented)** | 'Is Train' is blank in 68,784 rows of the current release (58,438 entries added after 2023 and 10,346 entries that were in the Dec 2023 release). Blank rows per release: {'2023-11-29': 384938, '2023-12-01': 1759, '2024-08-21': 37526, '2024-12-09': 68784}. What a blank means is not documented, and the training sets are not released, so the column cannot be checked. |
| G1-09 | "only one structure" | **matches** | 554,054 rows, 0 duplicated compositions. |
| G1-10 | "three versions of the compressed directories exist" | **matches** | by_id.zip holds 554,054 CIFs; the table has 554,054 rows; IDs only in the table: 0; only in the zip: 0. |
| G1-11 | "not all released materials remain stable according to this metric" | **matches** | The r2SCAN file has 139,541 entries; 36,021 are above the r2SCAN hull by more than 5e-5 eV/atom. 117,043 of the r2SCAN entries are in the current release, and 31,038 of those are above the r2SCAN hull. (The r2SCAN file predates the 2024 updates.) |
| G1-12 | "Re-introduce paper filters to remove un-physical energies; add 2" | **matches** | 67 entries removed, 0 added. Columns new in the file: none; non-empty counts before and after for the two columns: {'Dimensionality Cheon': (0, 383111), 'Is Train': (0, 383112)}. The two 'missing columns' were present in the 29 Nov file but empty or partly empty, and were filled on 1 Dec. |
| G1-13 | "Adjust threshold to 1meV/atom off the hull significantly" | **matches** | The 21 Aug 2024 file has 529,803 rows (Dec 2023: 384,871); 180,351 have All above 5e-5; the largest All is 0.001 eV/atom. |
| G1-14 | "We have updated this csv to ensure minimal overlap with newer" | **not_checkable (external_snapshots_not_released)** | 83,458 of the 384,871 entries in the Dec 2023 release are not in the current release. The external snapshots the overlap was removed against are not released, so the reason for each removal cannot be checked. |
| G1-15 | "52,000 new layered compounds similar to graphene" | **not_comparable (population_or_definition_not_released)** | Entries labelled '2D' in the released Dimensionality Cheon column, per release: {'2023-11-29': None, '2023-12-01': 3706, '2024-08-21': 4193, '2024-12-09': 4069}. The 52,000 likely counts a different population (for example all 2.2 million predictions) or a different definition of 'layered'; the released stable set does not reproduce it. |
| G1-16 | "the discovery of 2.2 million new crystals" | **not_checkable (population_not_released)** | Only the stable entries are released, not the full set of predictions. |
| G1-17 | "736 of our computational discoveries were independently realized" | **not_checkable (no_experimental_field_released)** | The release has no field linking entries to experimental realisations. |
| G1-18 | "528 potential lithium ion conductors" | **not_checkable (no_conductivity_field_released)** | The release has no conductivity or ion-transport field. |
| G1-19 | "GNoME expands the number of stable materials known to humanity to 421,000" | **not_comparable (known_set_not_released)** | 421,000 would be the GNoME additions plus the previously known stable set (the blog gives 48,000). With the Dec 2023 release's 384,871 on-hull entries, 48,000 + 384,871 = 432,871. The previously known set is not released in a form that reproduces the 48,000, so the total cannot be rebuilt exactly. |
| G1-20 | "improving the discovery rate from under 10% to over 80%" | **not_checkable (candidates_not_released)** | The candidate sets and the model's predictions are not released. |

### The "new stable material" claim, per material

Each of the materials gets a claim card saying exactly what its "new stable material" claim rests on (the ledger is generated locally by `cdm check gnome`; it is not redistributed). Summary:

- On the Dec 2024 PBE hull: 369,029; within 1 meV/atom but not on it: 185,025.
- Below the Materials Project hull alone (the '...MP' column; which MP snapshot is not documented): 544,445.
- r2SCAN: {'above_hull': 31038, 'not_computed': 437011, 'on_hull': 86005}.
- Geometry (shortest contact vs covalent radii): {'ok': 554032, 'short_contact': 22}.
- Table vs structure file: {'consistent': 554054}.
- In every one of the four releases: 291,212.
- Novelty against ICSD: not checkable (ICSD is not openly available). Near-duplicates: not checked here; see Widdowson, Kurlina, Anosova and Kurlin, arXiv 2610.13885.
- Ledger hash: `7006259765480d38…`

### Release history

| From | To | Rows | Added | Removed | Kept | Energy per atom changed | Columns added |
|---|---|---|---|---|---|---|---|
| 2023-11-29 | 2023-12-01 | 384,938 → 384,871 | 0 | 67 | 384,871 | 0 | — |
| 2023-12-01 | 2024-08-21 | 384,871 → 529,803 | 237,027 | 92,095 | 292,776 | 161 | Uncorrected Energy |
| 2024-08-21 | 2024-12-09 | 529,803 → 554,054 | 39,866 | 15,615 | 514,188 | 0 | Data Directory |

Earlier releases, checked with the same rules (history, not findings):

- 2023-11-29: G2-5 (69,109 exceptions), G2-6 (2 exceptions), G2-7 (0 exceptions, 2 unreadable), G2-8 (336 exceptions, 2 unreadable), G2-11 (15,005 exceptions).
- 2023-12-01: G2-5 (69,072 exceptions), G2-8 (336 exceptions), G2-11 (15,003 exceptions).
- 2024-08-21: G2-5 (95,862 exceptions), G2-8 (267 exceptions).

G2-5 differences in earlier releases come before the 21 Nov 2024 note "Ensure consistency in formation energies, provide used elemental references", so they are expected. G2-11 in the 2023 releases means that some compositions appear more than once (the current release has unique compositions). G2-7 "unreadable" means that the Space Group is missing in that row.

### Every check on the current release

| Check | What | Checked | Exceptions |
|---|---|---|---|
| G2-1 | NSites equals the number of atoms in Composition | 554,054 | 0 |
| G2-2 | Reduced Formula equals the reduced Composition | 554,054 | 0 |
| G2-3 | Elements equals the set of elements in Composition | 554,054 | 0 |
| G2-4 | Density equals mass / (N_A x Volume) in g/cm3 (relative 1e-3) | 554,054 | 0 |
| G2-5 | Formation Energy Per Atom equals (Corrected Energy - sum of elemental references) / atoms (1e-3 eV/atom) | 554,054 | 0 |
| G2-6 | Crystal System agrees with Space Group Number | 554,054 | 0 |
| G2-7 | Space Group symbol and number agree | 554,054 | 0 |
| G2-8 | Point Group is the point group of the listed Space Group | 554,054 | 288 |
| G2-9 | Hull columns ordered: All >= MP+OQMD (5e-5) and MP+OQMD >= MP (1e-4) | 554,054 | 0 |
| G2-10 | Every row meets the release criterion: All <= 0.001 eV/atom | 554,054 | 0 |
| G2-11 | MaterialId and Composition are unique | 554,054 | 0 |
| G2-12 | Volume > 0, NSites >= 1, Bandgap >= 0 where present | 554,054 | 0 |

| Check | What | Checked | Exceptions |
|---|---|---|---|
| G3-1 | Structure file composition equals the table's Composition | 554,054 | 0 |
| G3-2 | Number of sites in the structure file equals NSites | 554,054 | 0 |
| G3-3 | Cell volume in the structure file equals Volume (relative 1e-3) | 554,054 | 0 |
| G3-4 | Density from the structure file equals Density (g/cm3, relative 1e-3) | 554,054 | 0 |
| G3-5 | Space Group Number reproduced by spglib at one of the preregistered tolerances (0.01, 0.05, 0.1, 0.2) | 554,054 | 0 |
| G3-6 | Where Point Group disagrees with Space Group (G2-8): does the structure file reproduce the listed Point Group at a tight (0.01) or loose (0.1) tolerance? | 288 | 0 |
| G4-1 | Shortest interatomic distance at least 0.6 of the covalent radii sum (Cordero 2008), including each atom's own periodic image | 554,054 | 22 |

## Formal Conjectures (google-deepmind/formal-conjectures)

Lean statement metadata, and each Erdős problem's research status against the public erdosproblems database (teorth/erdosproblems). Every status disagreement was read by hand (`claims/fc5_review.yaml`).

Results hash: `e9d9a98539d3cfa9…`

### Checks

| Check | What | Checked | Exceptions |
|---|---|---|---|
| FC-1 | Attribute rules: one category from the allowed set; research statements have an AMS code; 'question' only on research; formal_proof kind allowed | 8,814 | 0 |
| FC-2 | AMS codes are MSC2020 top-level classes (the repository's own AMS.lean list) | 8,814 | 0 |
| FC-3 | formal_proof links: valid URL, no placeholders; research-solved links are Palomar entries or opted out | 1,196 | 0 |
| FC-4 | Each ErdosProblems/N.lean header links to erdosproblems.com/N | 1,018 | 0 |
| FC-5 | Erdős status drift: the file's research category agrees with the erdosproblems.com database status | 1,014 | 53 |
| FC-6 | Formal-proof drift (descriptive): the database records a Lean proof but the file's main statement has no formal_proof link | 1,014 | 24 |
| FC-7 | Coverage: database 'formalized: yes' without a file here, and files whose database entry says 'formalized: no' (descriptive) | 1,221 | 0 |

- **FC-1**: 8814 annotated declarations in 1846 files; categories: {'research solved': 3077, 'test': 2847, 'research open': 1905, 'API': 732, 'textbook': 253}
- **FC-3**: Palomar links: 41; GitHub links pinned to a commit: 978; following a branch: 157 (descriptive). The repository's own linter enforces the Palomar rule at build time; exceptions here may be test files or parser limits and are checked by hand
- **FC-5**: compared: 1014 (843 on the main statement erdos_N, the rest on the preregistered fallback); flagged by the preregistered rule: 53; not comparable: 141. Hand review of every flag: {'file_records_resolution': 38, 'withdrawn_rule_artifact': 9, 'file_answers_narrower_or_modified_statement': 5, 'different_scope': 1}

### Claims

| Claim | Quote | Verdict | What the files show |
|---|---|---|---|
| FC-C1 | "Mark a problem as solved" | **mismatch** | After hand review: 43 Erdős files tag the main statement research solved while the database records the problem as open-like, and 1 the reverse. These are disagreements between two sources, each with its evidence; most files record a 2026 resolution after the database's last status update. 9 preregistered flags were withdrawn as rule artifacts; 141 problems could not be compared (reasons listed). |

## AlphaEvolve problem repository (google-deepmind/alphaevolve_repository_of_problems)

Each page's status label against its own bounds table and against the paper (arXiv 2511.02864v3, transcribed blind to the labels); arithmetic on the pages; links; table structure; and every notebook re-run on CPU without network (`claims/alphaevolve_notebook_map.yaml`).

Results hash: `4851fae186e27966…`

### Checks

| Check | What | Checked | Exceptions |
|---|---|---|---|
| AE-1 | Pages 1..67 exist (README: '67 mathematical problems'), each title starts with its number, and every status.json ID has a page | 68 | 1 |
| AE-5 | Tables are well formed (<tr> closes before the next opens; tables close) | 68 | 2 |
| AE-2a | status.json label agrees with the page's own bounds table (AlphaEvolve rows cite Georgiev-Gómez-Serrano-Tao-Wagner) | 4 | 2 |
| AE-2b | status.json label agrees with what the AlphaEvolve paper states about the problem (arXiv 2511.02864v3) | 43 | 7 |
| AE-3 | Arithmetic statements '<closed form> = <decimal>' on the pages hold (the decimal equals the exact value rounded or truncated) | 2 | 1 |
| AE-4 | Links into the AlphaEvolve repositories point to files that exist (pinned commits) | 78 | 0 |
| AE-6 | Notebook re-runs show the values the paper states for AlphaEvolve (CPU, no network, 900 s) | 69 | 6 |
| AE-6a | Code cells parse and their imports exist in any Python version | 69 | 7 |
| AE-7 | Notebook section headings '## N. Title' use the number of the page with that title | 19 | 2 |

- **AE-1**: 68 pages; 43 status labels: {'world_record': 19, 'former_record': 4, 'worse_than_record': 8, 'matched_optimal': 12}
- **AE-2a**: 4 of 68 pages carry a bounds table
- **AE-2b**: 43 labelled problems; 2 not comparable (no numeric comparison in the paper); all 67 transcription records' quotes found verbatim
- **AE-3**: 0 statements with a left side that is not a closed form were skipped
- **AE-6**: 69 notebooks run; verdicts {'matches': 15, 'not_checkable': 48, 'mismatch': 6}; matches and reasons for not_checkable in claims/alphaevolve_notebook_map.yaml
- **AE-6a**: environment-independent defects only; missing third-party packages are not counted

### Claims

| Claim | Quote | Verdict | What the files show |
|---|---|---|---|
| AE-C1 | "world_record / former_record / worse_than_record / matched_optimal" | **mismatch** | Against the page tables: 2 of 4 disagree. Against the paper: 7 of 43 labelled problems. After hand review, 6 problems keep a disagreement: [2, 3, 5, 19, 36, 63]. status.json was last changed on 13 Nov 2025; some page tables were updated after that. |

## Materials claim gate (GNoME, with the Materials Project and the A-Lab)

Novelty against known structures (MP 2022-10-28 with its ICSD links and dates), duplicates within the release (our own AMD invariant, confirmed with StructureMatcher), Kurlin et al.'s necessary conditions, energy comparability, and the A-Lab claims.

Results hash: `91199909bcdf7947…`

### Checks

| Check | What | Checked | Exceptions |
|---|---|---|---|
| MG-2 | Novelty: no released GNoME material is the same structure as a Materials Project entry created before GNoME's candidate snapshot (2021-03-31) | 554,054 | 3 |
| MG-1 | Duplicates within the release (AMD L∞ ≤ δ; groups are connected components). Descriptive: compared in kind with Widdowson et al. 2026, Table 6 (GNoME2 geometric matches: 613 groups / 1,328 entries at 1e-4; 958 / 2,107 at 1e-3; 24,194 / 108,286 at 1e-2; no geochemical match up to 1e-2) | 554,054 | 0 |
| MG-3 | Kurlin condition 4 (bond geometry): no contact < 0.60 of the covalent sum, and no structure with > 25% of bonds deviating by > 0.30 | 554,053 | 25 |
| MG-4 | Kurlin condition 2 (utility): not_checkable (expert judgement); deterministic part: entries containing an element with no stable isotope (Tc, Pm, Z ≥ 84) | 554,054 | 0 |
| MG-5 | Energy comparability: GNoME vs MP formation energies for the same structure are not_comparable(pseudopotentials for Ga, Ge, Li, Mg, Na; MP2020 corrections; MP version) | 2 | 0 |
| MG-6 | A-Lab targets reported as made: is each one new to science? (supplementary literature table, MP 2022-10-28 ICSD links, nearest ICSD-linked MP structure) | 57 | 33 |

- **MG-2**: classes: {'novel_by_these_tests': 357920, 'prototype_by_amd_screen': 196129, 'same_structure_known': 5}; conflicts by dating tier (1 own snapshot file, 2 dated before 2021-03-31, 3 ICSD-linked, date unknown): {2: 3}; same structure but no date before the snapshot (not comparable): 2; of the conflicts, 0 match an MP entry linked to ICSD (experimentally reported). Prototype screen: normalised AMD <= 0.01; StructureMatcher (framework) agreed on 1887 of 2000 sampled pairs (94.35%). Local novelty distance (Å): median 0.0628, 5% 0.0197, share <= 0.01 0.9%, <= 0.05 37.1%
- **MG-1** (counts):

| Set | δ or test | Pairs | Confirmed | Groups (size ≥ 2) | Entries in groups | Largest group |
|---|---|---|---|---|---|---|
| current_release | 0.001 | 2149 | AMD candidates | 1690 | 3625 | 7 |
| current_release | 0.001_all_confirmed_species |  | 0 of 2,149 (95% CI 0.000–0.002) | 0 | 0 | 1 |
| current_release | 0.001_all_confirmed_framework |  | 2,144 of 2,149 (95% CI 0.995–0.999) | 1686 | 3616 | 7 |
| current_release | 0.01 | 996539 | AMD candidates | 35020 | 213007 | 7893 |
| current_release | 0.01_sample_confirmed_species |  | 0 of 2,000 (95% CI 0.000–0.002) |  |  |  |
| current_release | 0.01_sample_confirmed_framework |  | 1,999 of 2,000 (95% CI 0.997–1.000) |  |  |  |
| current_release | 0.05 | not computed: estimated 291,281,009 candidate pairs (5-coordinate bound) | | | | |
| current_release | 0.1 | not computed: estimated 1,204,719,089 candidate pairs (5-coordinate bound) | | | | |
| current_release | 1e-05_exploratory | 845 | 845 (species ignored) | 600 | 1301 | 7 |
| release_2023_ids_still_present | 0.001 | 950 | AMD candidates | 794 | 1671 | 6 |
| release_2023_ids_still_present | 0.01 | 229449 | AMD candidates | 20461 | 86747 | 3831 |

- **MG-3**: structures with bond statistics: 554053; mean |d/(r_i+r_j) - 1| median 0.067; flags: short 22, deviating 3; no radius or no bond: 1
- **MG-4**: 81669 of 554054 entries (14.7%) contain Tc, Pm or an element with Z ≥ 84; by element: {'Tc': 25055, 'Th': 24559, 'Pa': 12575, 'U': 7991, 'Ac': 7725, 'Np': 4166, 'Pu': 2754, 'Pm': 937}. Widdowson et al. 2026 also count Bi (weakly radioactive), so their totals are larger.
- **MG-5**: pairs: 2; GNoME − MP formation energy per atom (eV): median -0.0011, 5–95% [-0.0012, -0.0010], |diff| > 0.05: 0.0%
- **MG-6**: 57 targets; results {'Success': 33, 'Success (offline)': 2, 'Partial': 7, 'Failed': 15}; literature classes {'literature_with_database_code': 37, 'literature_without_code': 7, 'no_literature_found': 13}; targets whose own MP entry is ICSD-linked: 1. The paper's correction already states novelty meant 'new to the prediction platform'; these rows are the per-target evidence.

### Claims

| Claim | Quote | Verdict | What the files show |
|---|---|---|---|
| AL-C1 | "successfully synthesized more than 41 new materials" | **mismatch** | The blog says 'more than 41 new materials'. The Author Correction (doi:10.1038/s41586-025-09992-y) says the platform's conclusion held for 36 of its 40 reported successes, and that the novelty claims meant 'new to the prediction platform, not necessarily new to science'. The corrected abstract reads 'realized 36 compounds from a set of 57 targets' (found: True). The A-Lab supplementary literature table lists prior reports for 33 of the 35 targets marked Success. |
| AL-C2 | "An autonomous laboratory, the A-Lab, is presented that combines computations, literature data, machine learning and active learning, which discovered and synthe" | **mismatch** | The page's og:description (shown in link previews) still says '41 novel compounds from a set of 58 targets'; the corrected abstract on the same page says 36 of 57. This is publisher metadata, not a DeepMind release; noted for the authors. |
| MG-C1 | "380,000 ... new materials / 2.2 million new crystals" | **mismatch** | 3 of 554054 released entries are the same structure (StructureMatcher) as an MP entry created before 2021-03-31; 0 of those MP entries are ICSD-linked. 2 more match MP entries created later (not comparable). |
| MG-C2 | "We have updated this csv to ensure minimal overlap with newer versions of external datasets such as OQMD and MP, based on snapshots in June 2024." | **not_comparable (no threshold stated for 'minimal')** | 5 of 554054 entries are the same structure (StructureMatcher) as an entry of MP 2022-10-28, which is contained in MP as of June 2024. 'Minimal' has no stated threshold. |

## What this does not do

- No judgement of scientific merit; no DFT. ICSD itself is not read: experimental status comes from the ICSD links recorded in the Materials Project. Mathematical correctness of the results is not judged; what is checked is whether each statement agrees with the evidence shipped with it.
- Claims that the released files cannot test are marked `not_checkable` with the reason, never guessed.

## Reproduce

The method and code are withheld under the protect-first policy and are available to reviewers and collaborators on request. See [METHOD_ACCESS.md](../METHOD_ACCESS.md). The inputs remain pinned by hash in `inputs/MANIFEST.json`, and every results file in `results/` carries its own hash, so the published numbers can be checked against the originals.
