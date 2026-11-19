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
