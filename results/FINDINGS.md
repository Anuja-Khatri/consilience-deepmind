## The findings in plain words

Each item below was confirmed a second way (`VERIFICATION_LOG.md`). They are ordered by how useful a fix would be.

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
