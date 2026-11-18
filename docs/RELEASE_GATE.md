# Running the check before a release

A maintainer can run the same checks on a candidate release before publishing it.

1. Put the candidate files where `cdm fetch` would put the public ones (for example `data/gnome/stable_materials_summary.csv`), or point `CDM_DATA` at a folder laid out the same way.
2. Run `cdm fetch --refresh` to record the candidate's hashes. Then run `cdm check gnome` (or `cdm check imobench`) and `cdm report`.
3. Read `results/REPORT.md`. Any check that is not `pass`, and any claim that is not `matches`, is listed with the IDs involved.

A GitHub Actions job can do the same on every change to a benchmark file. For IMO Bench the full check takes about a second. For example:

```yaml
- run: pip install consilience-deepmind   # or pip install -e . from a checkout
- run: CDM_DATA=./release cdm check imobench
```

The checks are deterministic: the same files always give the same results hash.
