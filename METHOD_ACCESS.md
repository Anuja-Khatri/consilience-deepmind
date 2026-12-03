# Method access

This repository reports what was found when four public DeepMind science
releases (GNoME, AlphaEvolve, Formal Conjectures and IMO Bench) were checked
against the evidence shipped with them. Under The Consilience's protect-first
policy (3 December 2026), the method and code that produced these findings are
withheld from the public repository. They are available to reviewers and
collaborators on request.

## What is withheld

- the engine and the four check modules (`src/`);
- the design and release-gate documents (`docs/SPEC.md`, `docs/SPEC_V2.md`,
  `docs/RELEASE_GATE.md`);
- the per-claim review files that encode the check rules
  (`claims/alphaevolve_review.yaml`, `claims/fc5_review.yaml`);
- the tests;
- the packaging, build and continuous-integration files.

## What stays public here

- the report and the per-module certificates (`results/REPORT.md`,
  `results/CERTIFICATE_*.md`), with the verdicts and the numbers;
- the findings summary (`results/FINDINGS.md`);
- the run and verification logs (`results/RUNLOG.md`,
  `results/VERIFICATION_LOG.md`);
- the per-module results files (`results/*/results.json`) and the GNoME flagged
  identifiers (`results/gnome/flagged_ids.csv`);
- the preregistration and the limitations (`PREREGISTRATION.md`,
  `LIMITATIONS.md`);
- the evidence maps that resolve against the published papers and pages
  (`claims/gnome_claims.yaml`, `claims/alphaevolve_paper_evidence.yaml`,
  `claims/alphaevolve_notebook_map.yaml`);
- the pinned input manifest (`inputs/MANIFEST.json`).

The published findings name the public releases that were checked and carry the
verdicts with the limits stated.

## Commitment hash

The removed bundle for this pass is committed to:

```
sha256 = 97bd59bbc6a199c76fac17b6b3138716fffc0f77190ab8cd155b2b8f511c4cf1
```

The hash is SHA-256 over the sorted `path␠␠sha256(file)` list of the removed
files (two spaces between path and hash), the same form used across the other
Consilience repositories. The per-file list is held privately in
`consilience-docs/docs/ip-protection/REMOVED_MANIFEST.md`. Anyone holding the
originals can recompute it and confirm exactly what was withheld.

## Contact

Anuja Khatri, anuja@theconsilience.io

Method details are available to reviewers and collaborators on request.
