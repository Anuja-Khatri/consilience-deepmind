# Run log

| Step | Where | Time | Result |
|---|---|---|---|
| Inputs fetched and pinned | cloud container, 18 Nov 2026 | — | 20 files; hashes in `inputs/MANIFEST.json`; GCS md5 matched for every bucket object |
| Preregistration committed | commit 8f964c2 | before any full run | — |
| IMO Bench checks | 4 cores | about 1 s | results hash `c80d6551ef09a67e…` |
| GNoME structure files (G3/G4), all 554,054 CIFs | 4 processes, shared CPU | 1,098 s | 0 unparseable |
| GNoME table, claims, versions, cards | 1 core | about 3 min | results hash `a2a03077503e8dd8…` |
| Determinism | same machine, two consecutive GNoME runs | — | byte-identical `results.json` |
| Clean copy | fresh `git clone` and fresh virtual environment, same `data/` | — | tests pass; IMO Bench and GNoME `results.json` byte-identical to the committed ones. The structure-file step was reused from `data/derived/`, not re-run, in the clean copy |

Software: Python 3.12, pymatgen and spglib as installed by `pip install -e .` on 18–19 Nov 2026. A different pymatgen or spglib version could change symmetry results at the margins. Re-run G3 if that matters.

## v2 (19 November 2026)

| Step | Where | Time | Result |
|---|---|---|---|
| Preregistration v2, addenda v2.1–v2.4 | commits 34ad197, e1a3764, cdb6eff, e995a4e, 113f18e | before the matching full runs | — |
| New inputs pinned | cloud container | — | formal-conjectures, erdosproblems, alphaevolve_repository_of_problems and alphaevolve_results by commit; AlphaEvolve paper source v1 and v3; MP 2022-10-28 summary and provenance, and MP 2025-09-25 provenance (creation dates), by tree hash; A-Lab supplement, supplementary data, article and correction pages |
| Formal Conjectures checks | 1 core | about 1 min | 8,814 declarations; FC-5 hand review in `claims/fc5_review.yaml` |
| AlphaEvolve paper transcription | three blind transcribers, then quote check | — | 67 records, 220 quotes, all found verbatim in the v3 source |
| AlphaEvolve notebook runs | separate virtual environment (numba 0.68.1, jax 0.12.1, shapely, cma, trimesh, nbformat), 3 processes | about 16 min (one notebook reaches the 900 s limit) | 69 notebooks; logs in `data/derived/alphaevolve_runs/` |
| MP reference AMD (k = 100) | 2 processes | 253 s | 158,435 entries, 0 failures |
| GNoME AMD and bond geometry | 3 processes | 810 s | 554,054 CIFs, 0 failures |
| Materials gate (final run) | 4 processes (StructureMatcher), 1 core for the nearest-neighbour search | 2,515 s | results hash `91199909bcdf7947…`; an earlier run with the same method (before two reporting fields and the exploratory 1e-5 step were added) gave the same counts |

Software for v2: Python 3.13, pymatgen 2026.10.24, spglib 2.8.0, numpy 2.5.3, scipy 1.18.1, sympy 1.14.0.
| Clean-copy determinism (v2) | fresh `git clone` of 3ebf6f5, its own code, the same raw inputs, an **empty** derived folder | about 75 min | MP and GNoME AMD tables rebuilt bit-identical (`mp_amd.npy`, `gnome_amd.npy`; CSV contents identical); `results.json` for materials, formal_conjectures, alphaevolve and imobench **byte-identical** to the committed ones (hashes 91199909…, e9d9a985…, 4851fae1…, c80d6551…). The AlphaEvolve notebook logs are inputs to `cdm check alphaevolve` and were copied, not re-run: notebook timing (the one search that times out) is not deterministic. |
