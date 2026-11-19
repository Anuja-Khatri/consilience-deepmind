# Specification v2: the full scope

v2 adds three modules to v1 (`docs/SPEC.md`, which covers the GNoME release checks and IMO Bench). The verdict sets, receipts and determinism rules of v1 apply unchanged.

---

## M4. Formal Conjectures (`google-deepmind/formal-conjectures`)

**Inputs:**

- the repository at a pinned commit;
- the public Erdős problems database `teorth/erdosproblems` (`data/problems.yaml`, Apache-2.0) at a pinned commit.

**Parsing.** Every `.lean` file under `FormalConjectures/` is read as text. A declaration is `theorem` / `lemma` / `def` / `abbrev` / `instance` and its name. Its attributes are the `@[...]` block directly above it, which may span lines; a docstring may sit between them. Each attribute block is split into:

- `category` (with `question` / `question value`);
- `AMS` codes;
- `formal_proof using <kind> at "<url>"` clauses.

| ID | Check | Definition |
|---|---|---|
| FC-1 | Attribute rules from CONTRIBUTING.md | Every declaration with a `category` has exactly one category from {research open, research solved, textbook, API, test}; research statements have at least one AMS code; `question` only on research statements; `formal_proof` kind ∈ {formal_conjectures, lean4, other_system}. (Lean's own attribute code enforces some of this at build time; agreement here is expected and reported as such.) |
| FC-2 | AMS codes | Every code is an MSC2020 top-level class, using the list in the repository's own `FormalConjecturesUtil/Attributes/AMS.lean` |
| FC-3 | `formal_proof` links | URL syntax; placeholder hosts or paths (`example`); for `research solved`, whether the link is a Palomar entry or the declaration opts out with `set_option linter.style.formal_proof_palomar false` (descriptive: the linter enforces it); whether a GitHub link is pinned to a commit hash or follows a moving branch (descriptive) |
| FC-4 | Reference links | In `ErdosProblems/N.lean`, every link to erdosproblems.com/M has M = N, or is explained in the text as a related problem (descriptive list) |
| FC-5 | **Status drift (the main check)** | For each Erdős problem N that has a file, the file's status is taken from the declaration named `erdos_N`, or, if absent, from all `erdos_N…` research declarations: open, solved, or mixed. It is compared with the database `status.state`. Database states map to **solved-like** {proved, disproved, solved, each with or without "(Lean)"}, **open-like** {open, open (Lean)}, or **other** {falsifiable, decidable, verifiable, not provable, not disprovable, independent}, which is not comparable. Verdicts: `matches`; `mismatch` (the file says open while the database says solved-like, or the reverse); `not_comparable(<reason>)` for mixed or other. Each mismatch lists both dates (the database's `last_update` and the file's last change in the pinned history). |
| FC-6 | Formal-proof drift | Where the database's `formal_status` is "Lean" (or its status ends in "(Lean)") but the file's main declaration has no `formal_proof`: listed, descriptive. These are candidates for adding a link, not errors. |
| FC-7 | Coverage | Database problems with `formalized: yes` and no file here; files here whose problem the database marks `formalized: no` |

---

## M3. AlphaEvolve problem repository (`google-deepmind/alphaevolve_repository_of_problems`)

**Inputs:** the repository at a pinned commit: `problems/N.html` (a `problemData` object in each page's script), `status.json`, and the notebooks under `experiments/`.

| ID | Check | Definition |
|---|---|---|
| AE-1 | Pages | Every `problems/N.html` exists for N = 1…67 (README: "67 mathematical problems"); the title starts with "N."; `status.json` IDs exist |
| AE-2 | **Status against the page's own table** | Each bounds table has a caption that says upper or lower bound (or "best known", "optimal"). Rows hold a numeric bound (LaTeX parsed to a number where possible), a source and a date. AlphaEvolve rows are those whose source cites Georgiev–Gómez-Serrano–Tao–Wagner, the AlphaEvolve paper (Novikov et al.) or "AlphaEvolve". The rules: "world_record" holds if AlphaEvolve's best bound is the best in the table in the stated direction; "former_record" holds if AlphaEvolve's was best at its date and a later row is strictly better; "worse_than_record" holds if some row is strictly better than AlphaEvolve's best; "matched_optimal" holds if AlphaEvolve's bound equals a row labelled optimal or proved. Unparseable tables or unclear directions are `not_checkable` (reason) |
| AE-3 | Arithmetic statements | Patterns of the form `$<expression> = <decimal>$` where the expression evaluates in closed form (π, square roots, fractions, powers): evaluated exactly with sympy and compared with the stated decimal, which must equal the value rounded or truncated to the digits shown |
| AE-4 | Links | Links to files inside the repository (`…/blob/main/<path>`) point to existing files; the same for notebook links |
| AE-5 | Tables well formed | Every `<tr>` closes before the next opens; every `<table>` closes (html.parser stack) |
| AE-6 | **Constructions re-run** | For each notebook, the code cells run in a fresh subprocess with a timeout (no network, CPU only). Every printed number that the notebook labels as the score or bound is captured and compared with the page's AlphaEvolve bound at the precision shown. Outcomes: `matches` / `mismatch` / `not_checkable(reason: needs GPU, needs a missing file, timeout, no labelled score)`. Where a construction is a finite point set or polynomial with a closed-form objective, the objective is also recomputed in exact rational arithmetic (`fractions`) or with interval bounds |

---

## M1 v2. Materials claim gate

**Inputs:**

- **GNoME** (v1 inputs).
- **Materials Project reference**: `materialsproject-build` collections `2022-10-28/summary` (structure, `theoretical`, ICSD IDs, energies) and `2022-10-28/provenance` (`created_at`). CC BY 4.0.
- **A-Lab claims**: the MP IDs of the targets from the supplementary file of Szymanski et al., *Nature* 624, 86 (2023), with the success and "novel" labels read from its tables.

**The invariant.** The average minimum distance (AMD) of order k = 100 is computed for every structure (GNoME, MP, A-Lab targets). It is the mean, over the atoms in the unit cell, of the sorted distances to the k nearest atoms in the periodic crystal. It is written here from the published definition (Widdowson et al., *MATCH* 2022) using pymatgen's neighbour search, with no third-party AMD code. The metric is L∞ on the AMD vectors. Nearest neighbours are found with a k-d tree (scipy).

| ID | Check | Definition (thresholds fixed in PREREGISTRATION v2) |
|---|---|---|
| MG-1 | Duplicates within a release | Pairs with AMD L∞ ≤ δ, for δ ∈ {0.001, 0.01, 0.05, 0.1} Å. Pairs at δ = 0.01 are confirmed with StructureMatcher (default tolerances), both with species and with species ignored (geometry only). Duplicate groups are connected components. Counts are compared with Widdowson et al. 2026, Tables 5–6, for the 2023 release (GNoME1), as an independent replication |
| MG-2 | Novelty against known structures | For each claimed material, the nearest MP 2022-10-28 entry by AMD (any chemistry) and the nearest with the same reduced formula. The local novelty distance is the AMD L∞ distance to the nearest MP entry. Classes: **same structure known** (same reduced formula and StructureMatcher match); **known prototype** (the geometry-only match is an MP entry of a different composition); **novel at δ** otherwise. Each match records: whether the MP entry is experimental (ICSD IDs present) or theoretical, and its `created_at`. A same-structure match created before 2021-03-31 is `mismatch(novelty)`; one created later is `not_comparable(reference snapshot after GNoME's March 2021 candidate snapshot)` |
| MG-3 | Kurlin condition 4: bond geometry | For every atom pair within 1.25 × (r_cov,i + r_cov,j) (Cordero 2008 radii), the ratio d / (r_cov,i + r_cov,j). Per structure: the mean and maximum absolute deviation from 1, and the minimum ratio. Flags: minimum ratio < 0.60 (v1 rule, unchanged), or more than 25% of bonds deviating by more than 0.30. Every flag is hand-reviewed |
| MG-4 | Kurlin condition 2: utility | `not_checkable(expert judgement)`. The deterministic part is a flag for elements with no stable isotope (Tc, Pm, and Z ≥ 84) |
| MG-5 | Energy comparability | For GNoME entries with a same-structure MP match: GNoME and MP formation energies per atom, and their difference. Named setting differences: pseudopotential corrections (GNoME documents Ga, Ge, Li, Mg, Na), the MP2020 correction scheme, the MP version. The verdict is `not_comparable(<settings>)`, with the size of the difference reported. PBE vs r²SCAN as in v1 |
| MG-6 | A-Lab claims | For each A-Lab target: in MP 2022-10-28? Theoretical, or ICSD-linked? Same-structure or prototype matches among ICSD-linked MP entries, and the local novelty distance. The paper's "novel" label per target is compared with these, with named conditions (novelty by composition against ICSD, as the paper defines it, vs by structure) |
| MG-7 | Claim cards v2 | The v1 fields plus: duplicate group, novelty class with the matched MP ID and date, experimental flag, local novelty distance, bond deviations, energy comparison, radioactive flag |

**Compute.** AMD k = 100 for about 554,000 + 154,000 structures, with 4 workers. Estimated at about 1–2 hours; the actual time is recorded in RUNLOG. StructureMatcher runs only on candidate pairs.

**Outputs:**

- per-module `results.json`, flagged lists, report sections and certificates;
