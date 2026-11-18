# Consilience Release Check: GNoME and IMO Bench

**Every claim a public science release makes about itself, checked against the release's own files, with a receipt.**

Shown on two Google DeepMind releases:

- **GNoME**, the materials dataset;
- **IMO Bench**, the maths reasoning benchmarks.

Both are carefully made, and most checks pass; that is the main result. The few things that do not hold are small, specific and easy to fix. Each was confirmed a second way before being reported.

**Start here:**

- [`results/REPORT.md`](results/REPORT.md): what holds, what doesn't, and what can't be checked, in plain words.
- [`results/CERTIFICATE_GNOME.md`](results/CERTIFICATE_GNOME.md) and [`results/CERTIFICATE_IMOBENCH.md`](results/CERTIFICATE_IMOBENCH.md): one page each.
- [`results/VERIFICATION_LOG.md`](results/VERIFICATION_LOG.md): how each finding was double-checked.

## What it does

| | GNoME (files of 9 Dec 2024, plus three earlier releases) | IMO Bench (current and deprecated files) |
|---|---|---|
| **Claims against files** | 20 statements from the README, DATASET.md and the launch blog: counts, units, column definitions, version notes. Each is `matches`, `mismatch`, `not_comparable` (with the condition named) or `not_checkable` (with the reason) | 8 statements from the README: counts and version notes |
| **Internal consistency** | 12 checks on every row of each release, including recomputed density and formation energy, symmetry bookkeeping, hull columns and the release criterion | Strict parsing of every row, IDs, required fields, categories, LaTeX delimiters, GradingBench's points-to-reward mapping |
| **Table against structure files** | Every one of the 554,054 CIFs: composition, sites, volume, density, space group at four stated tolerances | ProofBench vs LeanProofBench vs GradingBench, and version diffs |
| **Plausibility** | Shortest interatomic contact against covalent radii, as a coarse screen | — |
| **Per-item output** | A "new stable material" claim card for each material, stating what the claim rests on: hull version, functional (PBE; r²SCAN where computed), the Materials Project 2021 snapshot. Novelty against ICSD is `not_checkable` | — |

**How a verdict is made.** Verdicts come from deterministic code. Inputs are pinned by hash in [`inputs/MANIFEST.json`](inputs/MANIFEST.json). The same files always give the same results hash. Every check and threshold was written down in [`PREREGISTRATION.md`](PREREGISTRATION.md) before the full runs.

## Run it

```bash
pip install -e .
cdm fetch                 # downloads the public files into data/ (about 1 GB) and checks their hashes
cdm check imobench        # about a second
cdm check gnome           # about an hour on 4 cores (most of it is the 554,054 structure files)
cdm report                # writes results/REPORT.md and the certificates
```

To run the same checks on a candidate release before publishing it, see [`docs/RELEASE_GATE.md`](docs/RELEASE_GATE.md).

## What it does not do

It makes no judgement of scientific merit, recomputes no DFT, does not check novelty against ICSD, and does not repeat the near-duplicate analysis published by Widdowson, Kurlina, Anosova and Kurlin (arXiv 2610.13885). See [`LIMITATIONS.md`](LIMITATIONS.md).

## Licences

- **Code:** Apache-2.0.
- **GNoME data** (Merchant et al., *Nature* 2023; google-deepmind/materials_discovery): CC BY-NC 4.0. It is **not** redistributed here; committed results quote IDs and counts with attribution.
- **IMO Bench** (Luong et al., EMNLP 2025; google-deepmind/superhuman): CC-BY 4.0.

Part of [The Consilience](https://theconsilience.io): checking AI-generated science against its own evidence.
