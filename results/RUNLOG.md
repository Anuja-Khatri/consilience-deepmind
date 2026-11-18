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
