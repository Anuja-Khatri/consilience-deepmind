# Consilience Release Check for DeepMind science releases

**Every claim a public science release makes about itself, checked against the evidence shipped with it, with a receipt.**

Four modules run on one engine. Each verdict is one of:

- `matches`;
- `mismatch`;
- `not_comparable`, with the condition named;
- `not_checkable`, with the reason.

> **Method and code.** The engine, the four check modules, the per-claim review
> rules and the design documents are withheld under The Consilience's
> protect-first policy. They are available to reviewers and collaborators on
> request: email anuja@theconsilience.io. See
> [`METHOD_ACCESS.md`](METHOD_ACCESS.md).

## How the checks were run

- **Everything, not a sample.** All 554,054 rows and all 554,054 structure files of the current GNoME release, plus the three earlier releases. All 69 AlphaEvolve notebooks re-run on CPU without network. All 8,814 annotated declarations in 1,846 Formal Conjectures files. Every row of every IMO Bench file.
- **Rules fixed before the results.** The checks, thresholds and tolerances were committed in [`PREREGISTRATION.md`](PREREGISTRATION.md) before any full run, and the git history shows the order. A small pilot ran first and is disclosed there. Every later change is a dated, disclosed addendum.
- **Pinned inputs.** Every input file is pinned by hash or commit in `inputs/MANIFEST.json`.
- **Every finding confirmed a second way.** A different parser, the raw bytes of the file, or an independent recomputation. The second method once caught a gap in the first, and it was fixed before results were written. See [`results/VERIFICATION_LOG.md`](results/VERIFICATION_LOG.md).
- **Reproducible exactly.** Two consecutive GNoME runs give byte-identical results, and a fresh clone reproduces the committed IMO Bench and GNoME results byte for byte. See [`results/RUNLOG.md`](results/RUNLOG.md).
- **What holds is reported too.** Most checks pass, and the report lists what holds in each module beside what does not.

| Module | Release | What is checked |
|---|---|---|
| **Materials claim check** | GNoME (554,054 materials), with the Materials Project and the A-Lab | Novelty against known structures; duplicates within the release; the published necessary conditions for a "new material" claim (bond geometry, radioactive elements); energy comparability; the A-Lab "new materials" claims; plus checks of every file, column and documented number |
| **AlphaEvolve problems** | google-deepmind/alphaevolve_repository_of_problems | Each status label against the page's own bounds table and against the paper (transcribed blind to the labels); arithmetic on the pages; links; table structure; every notebook re-run on CPU without network |
| **Formal Conjectures** | google-deepmind/formal-conjectures | Lean attribute rules, AMS codes, `formal_proof` links, and each Erdős problem's status against the public erdosproblems database |
| **IMO Bench** | google-deepmind/superhuman | Strict parsing, IDs, categories, LaTeX, grading maps, version diffs |

Most checks pass in every release, and that is the main result. The findings are specific and mostly easy to fix. They are listed for the maintainers, not as criticism.

**Start here:**

- [`results/REPORT.md`](results/REPORT.md): what holds, what doesn't and what can't be checked.
- `results/CERTIFICATE_*.md`: one page per module.
- [`results/VERIFICATION_LOG.md`](results/VERIFICATION_LOG.md): how each finding was confirmed.
- [`PREREGISTRATION.md`](PREREGISTRATION.md): what was fixed in advance, and every disclosed deviation.
- [`LIMITATIONS.md`](LIMITATIONS.md): what the results do and do not mean. Read it before quoting a number.

## Licences and credit

- **Code and method:** withheld; available on request. Earlier versions were released under their stated licences, and those releases are unchanged. See [`LICENSE`](LICENSE) and [`METHOD_ACCESS.md`](METHOD_ACCESS.md).
- **GNoME data:** CC BY-NC 4.0, **not** redistributed. Committed results quote IDs and counts with attribution.
- **Materials Project:** CC BY 4.0.
- **A-Lab paper and supplement:** Szymanski et al., *Nature* 2023, CC BY 4.0.
- **IMO Bench:** CC BY 4.0.
- **Formal Conjectures, teorth/erdosproblems and the AlphaEvolve repositories:** Apache-2.0.
- **The AlphaEvolve paper** (Georgiev, Gómez-Serrano, Tao, Wagner, arXiv 2511.02864) is quoted for verification.
- **The necessary conditions** for "new material" claims are from Widdowson, Kurlina, Anosova and Kurlin (2026), whose code is not used.

**How it was built.** The code, checks and reports were written with an AI coding assistant under Anuja Khatri's direction. The scope was set, and each decision reviewed and confirmed, under that direction. Every finding was confirmed a second way before it was reported (`results/VERIFICATION_LOG.md`).

Part of [The Consilience](https://theconsilience.io): checking AI-generated science against its own evidence.
