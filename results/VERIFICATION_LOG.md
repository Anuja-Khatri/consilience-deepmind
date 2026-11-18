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

## G1-01 and G1-02 (headline count vs released files)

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

Re-read with `csv`: 0 non-empty cells in 554,054 rows.

## G1-07 (two columns both described as relative to the Materials Project hull)

Re-read with `csv`: "Decomposition Energy Per Atom" equals "…MP" (within 5e-5) in 261,570 of 554,054 rows. This is the same as the checker.

## G1-15 ("52,000 new layered compounds")

Re-counted with `csv`: "Dimensionality Cheon" = `2D` in 3,706 rows of the Dec 2023 release and 4,069 of the current one. The blog figure likely refers to all predictions, not the released stable set. That is why the verdict is `not_comparable`.

## G1-08 (blank "Is Train", reported as not checkable, not as a finding)

Re-counted with `csv`: 68,784 blank cells in the current release (1,759 in Dec 2023).

## G1-19 ("421,000 stable materials known")

Arithmetic only: the blog's 48,000 previously known stable crystals plus the Dec 2023 release's 384,871 on-hull entries gives 432,871, not 421,000. The previously known set is not released in a form that reproduces 48,000, so the verdict is `not_comparable`. This is not a claim that 421,000 is wrong.
