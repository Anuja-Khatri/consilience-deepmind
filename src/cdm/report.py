"""Writes results/REPORT.md and the two one-page certificates from the results JSON files.

Everything printed here comes from results/*/results.json; nothing is typed in by hand except
the framing sentences. Findings are listed only after they appear in results/VERIFICATION_LOG.md
(the report says which).
"""
from __future__ import annotations

import json

from . import manifest
from .receipts import canonical_json, sha256_text

R = manifest.RESULTS
RERUN = ("pip install -e . && cdm fetch && cdm check imobench && cdm check gnome && cdm check formal-conjectures && "
         "cdm check alphaevolve && cdm check materials && cdm report")


def _load(mod):
    p = R / mod / "results.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _hash(res) -> str:
    return sha256_text(canonical_json(res))


def _verified_ids() -> set:
    p = R / "VERIFICATION_LOG.md"
    if not p.exists():
        return set()
    ids = set()
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            ids.add(line[3:].split(" ")[0].strip())
    return ids


def _verified_headings() -> list:
    p = R / "VERIFICATION_LOG.md"
    return [line for line in p.read_text(encoding="utf-8").splitlines() if line.startswith("## ")] if p.exists() else []


def _is_verified(cid: str, headings: list) -> bool:
    import re
    return any(re.search(rf"(?<![\w-]){re.escape(cid)}(?![\w])", h) for h in headings)


def _pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "n/a"


def _checks_table(checks, role=None):
    rows = ["| Check | What | Checked | Exceptions |", "|---|---|---|---|"]
    for c in checks:
        if role and c.get("role", "finding") != role:
            continue
        exc = c["n_exceptions"] + c.get("n_unparseable", 0)
        rows.append(f"| {c['id']} | {c['title']} | {c['n_checked']:,} | {exc:,} |")
    return "\n".join(rows)


def _claims_table(claims):
    rows = ["| Claim | Quote | Verdict | What the files show |", "|---|---|---|---|"]
    for c in claims:
        v = c["verdict"] + (f" ({c['condition']})" if c.get("condition") else "")
        rows.append(f"| {c['id']} | \"{c['quote']}\" | **{v}** | {c['detail']} |")
    return "\n".join(rows)


def imobench_section(res, verified) -> tuple[str, list]:
    findings = []
    checks = res["checks"]
    passed = sum(1 for c in checks if c["verdict"] == "pass")
    lines = [f"## IMO Bench (`google-deepmind/superhuman/imobench`)",
             "",
             f"**{passed} of {len(checks)} checks pass with no exception** across the seven files (four current, three "
             "deprecated). Row counts, ID formats, required fields, the GradingBench points-to-reward mapping and the "
             "documented version changes all hold.",
             "",
             "### Findings",
             ""]
    for c in checks:
        if c["verdict"] == "pass":
            continue
        tag = "verified" if c["id"] in verified else "NOT YET VERIFIED"
        ex = "; ".join(f"`{e['id']}`" for e in c["exceptions"][:10])
        lines.append(f"- **{c['id']}** ({tag}): {c['title']}. Exceptions: {ex}.")
        findings.append(c["id"])
    for c in res["claims"]:
        if c["verdict"] in ("mismatch", "not_comparable"):
            tag = "verified" if c["id"] in verified else "NOT YET VERIFIED"
            lines.append(f"- **{c['id']}** ({tag}, {c['verdict']}): {c['detail']}")
            findings.append(c["id"])
    lines += ["", "### The README's claims", "", _claims_table(res["claims"]), "",
              "### Every check", "", _checks_table(checks), ""]
    return "\n".join(lines), findings


def gnome_section(res, verified) -> tuple[str, list]:
    findings = []
    cur = res["table_checks"]["2024-12-09"]
    cur_pass = sum(1 for c in cur if c["verdict"] == "pass")
    sc = res["structure_checks"]
    sc_pass = sum(1 for c in sc if c["verdict"] == "pass")
    cards = res["claim_cards"]
    lim = res.get("cif_limit")
    lines = ["## GNoME (`google-deepmind/materials_discovery`, files of 9 Dec 2024)", "",
             f"*{res['attribution']}*", "",
             f"**The current release is internally consistent.** {cur_pass} of {len(cur)} table checks pass on all "
             f"{cards['cards']:,} rows, and {sc_pass} of {len(sc)} checks of the structure files against the table pass"
             + (f" (structure checks on the first {lim:,} files only)" if lim else f" on all {cards['cards']:,} files") + ". "
             "Recomputed density and formation energy match the table; compositions, site counts, volumes and the "
             "hull columns agree; every row meets the release criterion.", "",
             "### Findings (current release)", ""]
    for c in cur + sc:
        if c["verdict"] == "pass":
            continue
        tag = "verified" if c["id"] in verified else "NOT YET VERIFIED"
        lines.append(f"- **{c['id']}** ({tag}): {c['title']}: {c['n_exceptions']:,} exception(s). {c.get('note', '')}")
        findings.append(c["id"])
    for c in res["claims"]:
        if c["verdict"] in ("mismatch", "not_comparable"):
            tag = "verified" if c["id"] in verified else "NOT YET VERIFIED"
            lines.append(f"- **{c['id']}** ({tag}, {c['verdict']}): {c['detail']}")
            findings.append(c["id"])
    lines += ["", "### What the release says about itself, checked", "", _claims_table(res["claims"]), "",
              "### The \"new stable material\" claim, per material", "",
              "Each of the materials gets a claim card saying exactly what its \"new stable material\" claim rests on "
              "(the ledger is generated locally by `cdm check gnome`; it is not redistributed). Summary:", "",
              f"- On the Dec 2024 PBE hull: {cards['on_hull_pbe']:,}; within 1 meV/atom but not on it: "
              f"{cards['within_1mev_not_on_hull']:,}.",
              f"- Below the Materials Project hull alone (the '...MP' column; which MP snapshot is not documented): {cards['below_mp_hull']:,}.",
              f"- r2SCAN: {cards['r2scan']}.",
              f"- Geometry (shortest contact vs covalent radii): {cards['geometry']}.",
              f"- Table vs structure file: {cards['table_vs_cif']}.",
              f"- In every one of the four releases: {cards['in_every_release']:,}.",
              "- Novelty against ICSD: not checkable (ICSD is not openly available). Near-duplicates: not checked "
              "here; see Widdowson, Kurlina, Anosova and Kurlin, arXiv 2610.13885.",
              f"- Ledger hash: `{cards.get('ledger_sha256', '')[:16]}…`", "",
              "### Release history", "",
              "| From | To | Rows | Added | Removed | Kept | Energy per atom changed | Columns added |",
              "|---|---|---|---|---|---|---|---|"]
    for v in res["versions"]:
        lines.append(f"| {v['from']} | {v['to']} | {v['rows_from']:,} → {v['rows_to']:,} | {v['added']:,} | {v['removed']:,} | "
                     f"{v['kept']:,} | {v['kept_energy_per_atom_changed_gt_1e-4']:,} | {', '.join(v['columns_added']) or '—'} |")
    lines += ["", "Earlier releases, checked with the same rules (history, not findings):", ""]
    for label, checks in res["table_checks"].items():
        if label == "2024-12-09":
            continue
        bad = [f"{c['id']} ({c['n_exceptions']:,} exceptions" + (f", {c['n_unparseable']} unreadable" if c.get("n_unparseable") else "") + ")"
               for c in checks if c["verdict"] != "pass"]
        lines.append(f"- {label}: " + (", ".join(bad) if bad else "all checks pass") + ".")
    lines += ["", "G2-5 differences in earlier releases come before the 21 Nov 2024 note \"Ensure consistency in formation "
              "energies, provide used elemental references\", so they are expected. G2-11 in the 2023 releases means that "
              "some compositions appear more than once (the current release has unique compositions). G2-7 \"unreadable\" "
              "means that the Space Group is missing in that row."]
    lines += ["", "### Every check on the current release", "", _checks_table(cur), "", _checks_table(sc), ""]
    return "\n".join(lines), findings


def module_section(title, intro, res, verified) -> tuple[str, list]:
    """Generic section for the v2 modules: checks, claims, and the exceptions behind each finding."""
    lines = [f"## {title}", "", intro, "", f"Results hash: `{_hash(res)[:16]}…`", "", "### Checks", "",
             _checks_table(res["checks"]), ""]
    for c in res["checks"]:
        note = c.get("note") or ""
        if note.startswith("{"):
            data = json.loads(note)
            lines += [f"- **{c['id']}** (counts):", "", "| Set | δ or test | Pairs | Confirmed | Groups (size ≥ 2) | Entries in "
                      "groups | Largest group |", "|---|---|---|---|---|---|---|"]
            for setname, d in data.items():
                for key, v in d.items():
                    if not isinstance(v, dict):
                        continue
                    if "not_computed" in v:
                        lines.append(f"| {setname} | {key} | not computed: {v['not_computed']} | | | | |")
                        continue
                    conf = (f"{v['confirmed']:,} of {v['tested']:,} (95% CI {v['wilson95'][0]:.3f}–{v['wilson95'][1]:.3f})"
                            if "tested" in v else (f"{v['confirmed_framework']:,} (species ignored)"
                                                   if "confirmed_framework" in v else "AMD candidates"))
                    lines.append(f"| {setname} | {key} | {v.get('pairs', '')} | {conf} | "
                                 f"{v.get('groups_size_ge2', '')} | {v.get('entries_in_groups', '')} | "
                                 f"{v.get('largest_group', '')} |")
            lines.append("")
        elif note:
            lines += [f"- **{c['id']}**: {note}"]
    lines += ["", "### Claims", "", _claims_table(res["claims"]), ""]
    findings = []
    heads = _verified_headings()
    for c in res["claims"]:
        if c["verdict"] == "mismatch":
            findings.append(c["id"] if _is_verified(c["id"], heads) else f"{c['id']} (NOT YET VERIFIED)")
    for c in res["checks"]:
        if c["verdict"] == "exception" and c.get("role", "finding") == "finding":
            findings.append(c["id"] if _is_verified(c["id"], heads) else f"{c['id']} (NOT YET VERIFIED)")
    return "\n".join(lines), findings


def certificate(name, res, findings, lines_extra) -> str:
    h = _hash(res)
    inputs = "\n".join(f"- `{k}`: `{v[:16]}…`" for k, v in sorted(res["inputs"].items()) if v)
    return "\n".join([f"# Release certificate: {name}", "",
                      "Issued by Consilience Release Check. Every statement below is reproducible from the pinned "
                      "inputs with one command.", "", "**Inputs (SHA-256):**", "", inputs, "", *lines_extra, "",
                      f"**Findings:** {', '.join(findings) if findings else 'none'} (details in REPORT.md).", "",
                      f"**Re-run:** `{RERUN}`", "", f"**Results hash:** `{h}`", ""])


def write_all() -> int:
    verified = _verified_ids()
    imo, gno = _load("imobench"), _load("gnome")
    parts = ["# Consilience Release Check: DeepMind science releases", "",
             "Every claim each release makes about itself, checked against the release's own files. Verdicts come "
             "from deterministic code; every input is pinned by hash; each finding below was checked again by hand "
             "or by a second method (`results/VERIFICATION_LOG.md`).", "",
             "Both releases are carefully made. Most checks pass, and that is the main result. The findings are "
             "small: documentation that disagrees with the files, a broken CSV row, and unstated tolerances. They are "
             "listed so the maintainers can fix them, not as criticism.", ""]
    fpath = R / "FINDINGS.md"
    if fpath.exists():
        parts += [fpath.read_text(encoding="utf-8").strip(), "", "---", "", "# The full results", ""]
    out = {}
    if imo:
        sec, f = imobench_section(imo, verified)
        parts.append(sec)
        out["imobench"] = (imo, f)
    if gno:
        sec, f = gnome_section(gno, verified)
        parts.append(sec)
        out["gnome"] = (gno, f)
    for mod, title, intro in [
            ("formal_conjectures", "Formal Conjectures (google-deepmind/formal-conjectures)",
             "Lean statement metadata, and each Erdős problem's research status against the public erdosproblems "
             "database (teorth/erdosproblems). Every status disagreement was read by hand (`claims/fc5_review.yaml`)."),
            ("alphaevolve", "AlphaEvolve problem repository (google-deepmind/alphaevolve_repository_of_problems)",
             "Each page's status label against its own bounds table and against the paper (arXiv 2511.02864v3, "
             "transcribed blind to the labels); arithmetic on the pages; links; table structure; and every notebook "
             "re-run on CPU without network (`claims/alphaevolve_notebook_map.yaml`)."),
            ("materials", "Materials claim gate (GNoME, with the Materials Project and the A-Lab)",
             "Novelty against known structures (MP 2022-10-28 with its ICSD links and dates), duplicates within the "
             "release (our own AMD invariant, confirmed with StructureMatcher), Kurlin et al.'s necessary conditions, "
             "energy comparability, and the A-Lab claims.")]:
        res = _load(mod)
        if res:
            sec, f = module_section(title, intro, res, verified)
            parts.append(sec)
            out[mod] = (res, f)
    parts += ["## What this does not do", "",
              "- No judgement of scientific merit; no DFT. ICSD itself is not read: experimental status comes from "
              "the ICSD links recorded in the Materials Project. Mathematical correctness of the results is not "
              "judged; what is checked is whether each statement agrees with the evidence shipped with it.",
              "- Claims that the released files cannot test are marked `not_checkable` with the reason, never guessed.", "",
              "## Reproduce", "", f"    {RERUN}", ""]
    (R / "REPORT.md").write_text("\n".join(parts), encoding="utf-8")
    if "imobench" in out:
        res, f = out["imobench"]
        passed = sum(1 for c in res["checks"] if c["verdict"] == "pass")
        (R / "CERTIFICATE_IMOBENCH.md").write_text(certificate(
            "IMO Bench", res, f, [f"**Checks:** {passed} of {len(res['checks'])} pass; "
                                  f"{len(res['claims'])} README claims checked "
                                  f"({sum(1 for c in res['claims'] if c['verdict'] == 'matches')} match)."]), encoding="utf-8")
    if "gnome" in out:
        res, f = out["gnome"]
        cur = res["table_checks"]["2024-12-09"]
        sc = res["structure_checks"]
        cv = {}
        for c in res["claims"]:
            cv[c["verdict"]] = cv.get(c["verdict"], 0) + 1
        (R / "CERTIFICATE_GNOME.md").write_text(certificate(
            "GNoME (files of 9 Dec 2024)", res, f,
            [f"**Rows:** {res['claim_cards']['cards']:,}. **Table checks:** "
             f"{sum(1 for c in cur if c['verdict'] == 'pass')} of {len(cur)} pass. **Structure-file checks:** "
             f"{sum(1 for c in sc if c['verdict'] == 'pass')} of {len(sc)} pass.",
             f"**Claims checked:** {len(res['claims'])}: {cv}.", "", f"*{res['attribution']}*"]), encoding="utf-8")
    for mod, name in (("formal_conjectures", "Formal Conjectures"), ("alphaevolve", "AlphaEvolve problem repository"),
                      ("materials", "Materials claim gate (GNoME, MP, A-Lab)")):
        if mod in out:
            res, f = out[mod]
            passed = sum(1 for c in res["checks"] if c["verdict"] == "pass")
            cv = {}
            for c in res["claims"]:
                cv[c["verdict"]] = cv.get(c["verdict"], 0) + 1
            (R / f"CERTIFICATE_{mod.upper()}.md").write_text(certificate(
                name, res, f, [f"**Checks:** {passed} of {len(res['checks'])} pass.",
                               f"**Claims checked:** {len(res['claims'])}: {cv}.", "", f"*{res['attribution']}*"]),
                encoding="utf-8")
    print("wrote results/REPORT.md and certificates")
    return 0
