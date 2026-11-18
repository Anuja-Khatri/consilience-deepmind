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
