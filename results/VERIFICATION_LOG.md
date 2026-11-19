# Verification log

Every item reported as a finding is checked a second way: with a different parser, by reading the raw bytes of the file, or by recomputing it independently. Each heading starts with the check or claim ID used in the results. The report marks findings that have no entry here as "NOT YET VERIFIED".

---

# IMO Bench

## B1-1:answerbench_v2 (imo-bench-algebra-036 does not parse into six fields)

- **First method:** Python's `csv` module reads the row as 5 fields instead of 6.
- **Second method (pandas):** `pd.read_csv("answerbench_v2.csv")` gives `Short Answer = 'Algebra'`, `Category = 'Functional Equation'`, `Subcategory = 'Iran 2002'` and `Source = NaN` for this row. So the row parses, but every field after the problem is shifted one column to the left.
- **Raw bytes:** the row contains 3 double-quote characters. The Problem field opens with `"` but is never closed before the `,"$Y(x)=A+\frac{B}{x}-x$",Algebra,...` that follows. So the answer and the rest of the line become part of the Problem field until the next quote.
- **Deprecated v1:** the same row parses correctly, with Short Answer `$Y(x)=A+\frac{B}{x}-x$` followed by a newline. The break was introduced with v2.
- **Effect:** anyone scoring AnswerBench v2 by reading the CSV gets the gold answer "Algebra" for this problem. One row of 400.
- **Fix:** add a closing `"` after `\]` at the end of the Problem text (before `,"$Y(x)=…`).

## B2-3:answerbench_v2 (same row: Category read as "Functional Equation")

This is the same defect as B1-1, seen through the category check. It is not a separate finding.

## B5-4 (regression)

This is the same row: it parses in `answerbench.csv` (v1) and not in `answerbench_v2.csv`. It is not a separate finding.

## B2-4:answerbench_v2 (LaTeX delimiters)

Read by hand in the raw file:

- `imo-bench-algebra-097`, Short Answer: `$\lfloor\varphi n\rfloor$, where $\varphi = \frac{\sqrt{5}+1}{2}`. The second `$` math span is never closed. The same text is in v1.
- `imo-bench-geometry-096`, Short Answer: `$\frac{7}{18}`, with no closing `$`. In v1 the answer was `$\frac{5}{8}$`, so the v2 correction changed the value and dropped the closing `$`.
- `imo-bench-combinatorics-004`, Problem: `$\{1, 2, \ldots, 191}$`. The set opens with `\{` but closes with a plain `}` instead of `\}`, so a LaTeX renderer reports an unbalanced brace. The same text is in v1.

**Effect:** small. A renderer may fail on these strings, and an exact string comparison against a model answer such as `$\frac{7}{18}$` fails on the missing `$`.

## B-C8 (GradingBench uses the ProofBench v1 text)

- All 1,000 GradingBench problem texts equal the deprecated `proofbench.csv` text (string equality). 970 also equal v2.
- The 30 rows for `PB-Advanced-022` equal v1 and not v2. The v1→v2 change swaps two letters (`B'\neq B` → `C'\neq C` and `C'\neq C` → `B'\neq B`). This is the typo the README says v2 fixed.
- **Interpretation (stated as uncertain):** GradingBench's responses were presumably written against the v1 text, so keeping v1 may be deliberate. The README does not say which version GradingBench follows, which matters only for these 30 rows.

---

# GNoME

Unless a different method is named, each item was re-counted with Python's `csv` module, reading the raw text with no pandas type inference. The checker itself uses pandas.

## G1-01 (headline count vs released files)

Rows with All ≤ 5e-5 eV/atom, re-counted with `csv`:

| Release | Rows | On the hull |
|---|---|---|
| 2023-11-29 | 384,938 | 384,938 |
| 2023-12-01 | 384,871 | 384,871 |
| 2024-08-21 | 529,803 | 349,452 |
| 2024-12-09 | 554,054 | 369,029 |

These are the same as the checker's numbers. None is about 381,000 or 380,000, so the verdict is `not_comparable`, not `mismatch`. The headline may rest on a filter or population the release does not include.

## G1-05 (Density documented as Å^3/atom)

- **Checker:** pymatgen `Composition.weight` and Volume give the density in g/cm³; the largest relative difference from the column over all 554,054 rows is about 8e-5.
- **Second method:** element masses summed by hand from the formula string with a regular expression, on every 50th row. The largest relative difference is 3.4e-5.
- **Third method:** G3-4 compares the density computed from each structure file with the column.
- In Å³/atom the column's median would be about 19.9; its median is 8.39. The values are right and the documented unit is not.

## G1-06 (the "…Relative" column is empty)

Re-read with `csv`: 0 non-empty cells in 554,054 rows. The 21 Aug 2024 file has the same column filled in all 529,803 rows (sample values -0.0056, 0.0009, 0.0002). So the values were present in the August 2024 release and are missing from the December 2024 one, which looks like a loss during that update. The 2023 files had the column empty too.

## G1-07 (two columns both described as relative to the Materials Project hull)

Re-read with `csv`: "Decomposition Energy Per Atom" equals "…MP" (within 5e-5) in 261,570 of 554,054 rows. This is the same as the checker.

## G1-15 ("52,000 new layered compounds")

Re-counted with `csv`: "Dimensionality Cheon" = `2D` in 3,706 rows of the Dec 2023 release and 4,069 of the current one. The blog figure likely refers to all predictions, not the released stable set. That is why the verdict is `not_comparable`.

## G1-08 (blank "Is Train", reported as not checkable, not as a finding)

Re-counted with `csv`: 68,784 blank cells in the current release (1,759 in Dec 2023).

## G1-19 ("421,000 stable materials known")

Arithmetic only: the blog's 48,000 previously known stable crystals plus the Dec 2023 release's 384,871 on-hull entries gives 432,871, not 421,000. The previously known set is not released in a form that reproduces 48,000, so the verdict is `not_comparable`. This is not a claim that 421,000 is wrong.

## G1-02 ("380,000" in the blog)

These are the same counts as G1-01, re-counted above with `csv`. The verdict is `not_comparable`.

## G2-8 (Point Group is not the point group of the listed Space Group in 288 rows)

- **Checker:** pymatgen's space-group table gives the point group of each listed space group. In 288 rows the listed Point Group differs, and in every one it is a lower-symmetry group (it has fewer symmetry operations). Earlier releases show the same thing: 336, 336 and 267 rows.
- **Second method:** recompute the point group from each structure file with spglib. The listed Point Group is reproduced at symprec 0.01 in 149 of the 288 rows and at 0.1 in none. That 0.01 test was preregistered as part of G3-6.
- **Exploratory (not preregistered, reported as such):** for the other 139, symprec values of 1e-5, 1e-4, 1e-3 and 0.005 were also tried. The listed Point Group is reproduced at one of them for 59 more rows: 32 at 1e-5, 12 at 1e-4, 8 at 1e-3 and 7 at 0.005. For 80 rows no tolerance tried reproduces it.
- **Reading:** for 208 of 288 rows the evidence points to the Point Group being computed at a tighter tolerance than the Space Group. For 80 rows the source of the listed Point Group is unexplained. The Space Group itself is always reproduced (G3-5: by symprec 0.1 for every structure).

## G4-1 (22 structures with a contact under 60% of the covalent radii sum)

- **All 22 share one pattern:** the shortest contact is between Ce and a 3d metal (21 Ce–Mn, 1 Ce–Fe), at 2.06–2.12 Å. That is 58.4–60.0% of the Cordero covalent radii sum (Ce 2.04 Å, Mn 1.50 Å, Fe 1.42 Å). All 22 are on or essentially on the PBE hull.
- **Second method:** in three of them (022add7502, 0c848a55f1, 0feacec0de), the Ce neighbour lists were recomputed with pymatgen `get_neighbors` (a different code path from the distance matrix). This gives the same shortest contacts: Ce–Mn 2.165 Å (in the full cell, slightly different from the 2.10 Å minimum over all Ce), Ce–Mn 2.084 Å and Ce–Fe 2.056 Å. The next neighbours are at 2.8–3.0 Å.
- **How to read this:** the values sit just under the preregistered 0.60 threshold, and Ce's large covalent radius affects the ratio. This is a screen, not a physics verdict. The finding is "22 structures share an unusually short Ce–3d-metal contact; worth a look by a materials scientist". It is not "these structures are wrong".

---

# Formal Conjectures (M4)

## FC-1 to FC-4 (attribute rules, AMS codes, formal_proof links, header links): all pass

- **First method:** the regex parser in `src/cdm/formalconj/run.py`, over 8,814 annotated declarations in 1,846 files.
- **Second method:** an independent line-based reader (it walks up from each `theorem erdos_N` line to the `@[` that opens its attribute block). It found the same main-statement categories and `formal_proof` presence for every Erdős file.
- **A parser gap found by the second method and fixed before the results were written:** an attribute block followed by a `-- comment` on the same line (for example `ErdosProblems/228.lean`, line 39) was skipped by the first parser. 3 declarations were affected. The fix is in the regex, and the results above include them.
- **Expected agreement:** the repository's Lean attribute code and the Palomar linter enforce most of FC-1 and FC-3 at build time. A pass here confirms that the metadata a reader sees matches those rules. It is not news.

## FC-5 / FC-C1 (status drift against the Erdős problems database)

- **Preregistered rule:** the main statement is the declaration named `erdos_N`. If there is none, all `erdos_N…` research declarations are used (the "fallback").
- **First method:** that rule flagged **53** of 1,014 compared problems: 52 where the file tags the statement research solved while the database says open (or open (Lean)), and 1 the other way.
- **Second method (hand review of all 53):** each flagged file was read at the pinned commit, together with its database entry at the pinned commit. The record for each problem is in `claims/fc5_review.yaml`. The independent line reader above also reproduced exactly the same 44 flags among files that have a declaration named `erdos_N`.
- **Result of the review:**
  - **9 withdrawn (rule artifacts).** All 9 came from the fallback, which matched variants or partial results (known bounds such as `erdos_1084.variants.upper_d1`, "f₁(n) = n − 1") instead of the problem's main question. In two cases the main question exists under a name the rule cannot see: `erdos_18a/b/c`, which are research open, and `Erdos304.upper_bound`. These are not reported as findings. **Deviation from the preregistration:** the fallback is kept in the results for transparency, but its flags do not reach the claim. This is disclosed in `PREREGISTRATION.md`.
  - **38: the file records a resolution.** The docstring of `erdos_N` states the answer and its source: a 2024–2026 paper, a forum proof, or an AI-assisted proof (for example, Erdős 3: "This was proved by an internal OpenAI model in September 2026"). 34 of the 38 also link a formal proof. In every one of these, the database's last status update is earlier than the file's last change.
  - **5: the file answers a narrower or modified statement.** It says so itself: 604 ("this weak formulation was proved"), 769 and 970 (the "in particular" question was answered; the general question "remains open"), 1033 ("estimating h(n) is still open"), and 1212 ("a strengthened version").
  - **1: different scope** (321). The database says solved (the asymptotic order is known). The file's main statement asks for the exact value of R(N), which is open.
- **Context that changes how this should be read:**
  - The database's README records that, from 6 October 2026, erdosproblems.com no longer displays problem statuses. The database's latest status update in this snapshot is 11 October 2026.
  - For 522 the database says the status "remains open" because the Lean proof is "not yet digested by a human reader".
  - So these are **disagreements between two sources that use different standards of evidence and different update rhythms**. They are not errors in either. The useful output is the list itself, with each side's evidence, for the maintainers of both to reconcile.
- **Not checked:** whether each recorded resolution is mathematically correct. That is outside this tool.

## FC-6 (the database records a Lean proof; the file's main statement links none): 24, descriptive

- **First method:** parser. **Second method:** the independent line reader gives the same 24 problems.
- Some database entries give a URL for the Lean proof (for example 146, 180, 651, 994, 1129). Those are candidates for a `formal_proof` link. They are not errors.

## FC-7 (coverage): pass

Every database entry marked `formalized: yes` has a file, and no file's entry is marked `formalized: no`.

---

# AlphaEvolve problem repository (M3)

## AE-2a / AE-2b / AE-C1 (status labels)

- **First method.** The rules in PREREGISTRATION addendum v2.1 are applied to:
  - the bounds tables on the pages (4 pages have one);
  - a blind transcription of the paper (`claims/alphaevolve_paper_evidence.yaml`). Its 220 quotes are each found verbatim in the pinned arXiv v3 source; the run fails otherwise.
- **Second method.** Every disagreement was re-read by hand: in the page at the pinned commit, and in paper versions 1 and 3. The record is in `claims/alphaevolve_review.yaml`.
- **`status.json` was last changed on 13 Nov 2025** (`git log -- status.json`). The page tables for problems 2, 3 and 5 were edited in Dec 2025 and Jan 2026.
- **Kept after review (6):**
  - **Problems 2 and 5** (label `world_record`). The page's own table now lists a later, smaller upper bound by Yuksekgonul et al. (Jan 2026): 1.5029 below AlphaEvolve's 1.5032 (problem 2), and 0.380876 below 0.380924 (problem 5). By the table, the label is now `former_record`.
  - **Problems 3 and 36** (label `former_record`). Both paper versions report a later AlphaEvolve result that beats the later outside results:
    - problem 3: "eventually improved the lower bound to C ≥ 0.961", against Boyer–Li's 0.901564;
    - problem 36: "a new construction that surpasses these recent bounds".

    The label may intentionally refer to the first published construction. If so, the problem 3 table omits the paper's 0.961. Either way, the label, the table and the paper say different things.
  - **Problems 19 and 63** (label `matched_optimal`). The paper's wording is weaker than "optimal":
    - problem 19: the circle "corresponds to the conjectured lower bound of 1"; Benguria–Loss conjectured it, it is not proved;
    - problem 63: Romik's sofa was found only "within 1.5%", and it is a conjectured optimum.
- **Withdrawn (1).** Problem 38 (factoring N!). The paper reports per-N results. A single label cannot be compared with them.
- **Not comparable (2).** Problems 6 and 28: the paper gives no numeric comparison.

## AE-3 (arithmetic): problem 2, "$\pi/2 = 1.57059$"

- **First method.** sympy gives π/2 = 1.5707963…; rounded to 5 decimals, 1.57080; truncated, 1.57079.
- **Second method.** Python `math.pi/2` = 1.5707963267948966. The paper (v1 and v3) writes "$\pi/2 = 1.57079\dots$".
- **Conclusion.** The page has a digit slip (59 for 79). The other closed-form statement checked (problem 3, log 16/π = 0.88254) holds.

## AE-5 (table structure): problem 2

Reading the raw problemData text: the row for 1.5032 (20 Dec 2025) has no `</tr>`. The next row opens, and a stray `</tr>` follows it (lines 42–47 of the comments field). Browsers recover from this, so it does not change what the page shows. It is listed as a fix.

## AE-1 (pages): page 68

`problems/68.html` exists since the initial commit (5 Nov 2025). The README says the repository has 67 problems. Page 68's problemData (title "68. Logic puzzles", statement and comments) is identical to page 67's; only 67 has the navigation CSS block. It is a leftover duplicate page.

## AE-6 (notebook re-runs): the six mismatches, each recomputed independently

The notebooks were run by `python -m cdm.alphaevolve.notebooks`. Settings:

- all code cells in order, in a fresh subprocess, CPU, no network, 900 s;
- a cell that failed was retried once after the in-order pass;
- the value of a cell's final expression is shown as Jupyter shows it.

**Runner change (disclosed).** The first run did not show final-expression values. It was re-run with that added before any verdict was written.

Each mismatch was then recomputed outside the notebook, with our own code:

- **Tammes (problem 34).** The minimum pairwise distance of the shipped coordinates, after renormalising them to the unit sphere (their norms already differ from 1 by ≤ 2.2e-16):

  | N | Shipped coordinates | Paper's AlphaEvolve score |
  |---|---|---|
  | 50 | 0.5134718904 | 0.513472033 |
  | 100 | 0.3650021766 | 0.3650062845 |
  | 200 | 0.2581568433 | 0.26081521504 |

  N = 3, 7, 12, 25 and 32 agree to every digit the paper gives.
- **2-D Kakeya, parallelograms (problem 9).** The union area is computed by integrating, over 100,001 horizontal slices, the exact length of the union of the slice intervals [x_j + y·j/n, x_j + y·j/n + 1/n]. This is a different method from the notebook's shapely polygon union. Smaller is better.

  | n | AlphaEvolve | Keich |
  |---|---|---|
  | 16 | 0.329726 | 0.328776 |
  | 32 | 0.288389 | 0.274613 |

  This agrees with the notebook's printed values to 4–6 digits.
- **Erdős discrepancy (problem 40), unlinked notebook.** The completely multiplicative sequence from the "Evolved Code" cell (primes above 97 map to +1, as in the code) was recomputed. Its maximum homogeneous discrepancy on 1..380 is 67 (at d = 1, k = 375). Its longest prefix with discrepancy ≤ 2 is 8.
- **Furstenberg–Sárközy, unlinked notebook.** Direct enumeration of pairwise differences:
  - in {0, 5, 27, …, 178} mod 205, 9 pairs differ by a nonzero square (e.g. 76 − 27 = 49);
  - in the mod-91 set, 15 pairs differ by a nonzero cube.
- **Squares in a square, unlinked notebook.** In exact rationals:
  - the side-1/3 square centred at (11/12, 11/12) reaches 13/12 > 1;
  - pairs (7, 9) and (8, 9) overlap.
- **Beat the average, unlinked notebook.** The notebook's own success event, P(x₁+x₂+x₃ < 2x₄), computed exactly for the shipped measure: 7062063/25000000 = 0.28248. The cell comment claims ≥ 0.389.

**Checked and found correct, despite misleading printed output.** In `block_stacking.ipynb` and `block_stacking_problem.ipynb`, the printed verification scores the *initial* program. The evolved functions, scored with each notebook's own evaluator, reach 0.5·Hₙ (to 1e-12) for every n tested.

## AE-6a (cells that cannot run): read directly from the notebook JSON

- `ovals_problem.ipynb`, cell 0, line 44: `if curr_score  best_score:` (the comparison operator is missing).
- `arithmetic_kakeya_conjecture.ipynb`, cell 0, line 242: `) -> tuple[dict[str, float], dict[str, str]]:` (the `def` line before it is missing).
- `no_5_on_a_sphere.ipynb`, cells 4–6: an opening `"""` that is never closed.
- `classical_inequalities.ipynb`, cell 9, and `difference_bases.ipynb`, cell 2: `from collections.abc import … Tuple …` (and `Any`). Python's `collections.abc` has never defined these names; they live in `typing`.

## AE-7 (headings)

- `furstenberg_sarkozy/furstenberg_sarkozy.ipynb` is headed "## 32. Furstenberg-Sárközy Problem"; that problem is page 31.
- `rudin_problem/rudin_problem.ipynb` is headed "## 58. Rudin problem for polynomials"; that problem is page 57.

Both are confirmed against the page titles.
