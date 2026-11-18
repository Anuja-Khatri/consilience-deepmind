"""Module B: IMO Bench (google-deepmind/superhuman/imobench). See docs/SPEC.md §5."""
from __future__ import annotations

import csv
import io
import re
from collections import Counter

from .. import manifest
from ..receipts import write_results
from ..verdicts import check, claim

csv.field_size_limit(1 << 30)

FILES = {
    "answerbench_v2": "imobench/answerbench_v2.csv",
    "answerbench_v1": "imobench/answerbench.csv",
    "proofbench_v2": "imobench/proofbench_v2.csv",
    "proofbench_v1": "imobench/proofbench.csv",
    "gradingbench": "imobench/gradingbench.csv",
    "leanproofbench_v2": "imobench/lean_proof_bench_v2.csv",
    "leanproofbench_v1": "imobench/lean_proof_bench.csv",
}
README = "docs/imobench_README.md"
EXPECTED_ROWS = {"answerbench": 400, "proofbench": 60, "gradingbench": 1000, "leanproofbench": 60}
ID_PATTERNS = {
    "answerbench": re.compile(r"^imo-bench-(algebra|combinatorics|geometry|number_theory|number-theory)-\d{3}$"),
    "proofbench": re.compile(r"^PB-(Basic|Advanced)-\d{3}$"),
    "leanproofbench": re.compile(r"^PB-(Basic|Advanced)-\d{3}$"),
    "gradingbench": re.compile(r"^GB-\d{4}$"),
}
ANSWER_CATEGORIES = {"Algebra", "Combinatorics", "Geometry", "Number theory"}
REWARD_BY_POINTS_EXPECTED = {0: "Incorrect", 1: "Partial", 2: "Partial", 3: "Partial",
                             4: "Almost", 5: "Almost", 6: "Almost", 7: "Correct"}
SRC = "https://github.com/google-deepmind/superhuman/tree/main/imobench"


def family(key: str) -> str:
    return key.rsplit("_", 1)[0] if key[-3:] in ("_v1", "_v2") else key


def read(key: str) -> tuple[list, list, str]:
    raw = manifest.path(FILES[key]).read_bytes().decode("utf-8")
    rows = list(csv.reader(io.StringIO(raw)))
    return rows[0], rows[1:], raw


def short(s: str, n: int = 60) -> str:
    s = s.replace("\n", "\\n")
    return s if len(s) <= n else s[:n] + "…"


def balanced(s: str) -> list:
    """Unbalanced $ (count of unescaped $ odd) and braces. Descriptive only."""
    out = []
    t = s.replace("\\$", "")
    if t.count("$") % 2:
        out.append("odd number of $")
    depth = 0
    for ch in s.replace("\\{", "").replace("\\}", ""):
        depth += ch == "{"
        depth -= ch == "}"
        if depth < 0:
            break
    if depth != 0:
        out.append("unbalanced braces")
    return out


def run() -> int:
    manifest.verify_present(list(FILES.values()) + [README])
    data = {k: read(k) for k in FILES}
    checks, claims_out = [], []

    # ---------------- B1-1 strict parse, every file
    for key, (hdr, body, raw) in sorted(data.items()):
        exc = []
        for i, r in enumerate(body, start=2):
            if len(r) != len(hdr):
                exc.append({"id": r[0] if r else f"line{i}", "row": i - 1, "fields": len(r),
                            "expected_fields": len(hdr), "field_starts": [short(x) for x in r]})
        checks.append(check(f"B1-1:{key}", f"{key}: every row has the header's {len(hdr)} fields "
                            "(Python csv, default dialect)", len(body), exc))

    # ---------------- B1-2 row counts (current files only)
    exc = []
    for key in ("answerbench_v2", "proofbench_v2", "gradingbench", "leanproofbench_v2"):
        n = len(data[key][1])
        if n != EXPECTED_ROWS[family(key)]:
            exc.append({"id": key, "rows": n, "expected": EXPECTED_ROWS[family(key)]})
    checks.append(check("B1-2", "Row counts: AnswerBench 400, ProofBench 60, GradingBench 1000, "
                        "LeanProofBench 60", 4, exc))

    # ---------------- B2 ids, required fields, categories, LaTeX balance
    for key, (hdr, body, _) in sorted(data.items()):
        fam = family(key)
        ids = [r[0] for r in body if r]
        dup = [k for k, v in Counter(ids).items() if v > 1]
        badid = [i for i in ids if not ID_PATTERNS[fam].match(i)]
        exc = [{"id": d, "problem": "duplicate"} for d in dup] + [{"id": b, "problem": "pattern"} for b in badid]
        checks.append(check(f"B2-1:{key}", f"{key}: IDs unique and well formed", len(ids), exc))
        exc = []
        for r in body:
            if len(r) != len(hdr):
                continue  # reported by B1-1
            for col, val in zip(hdr, r):
                if not val.strip() and col not in ("Short Answer", "Solution", "Grading guidelines"):
                    exc.append({"id": r[0], "empty_field": col})
        checks.append(check(f"B2-2:{key}", f"{key}: required fields non-empty", len(body), exc,
                            note="Short Answer, Solution and Grading guidelines may legitimately be empty"))
    hdr, body, _ = data["answerbench_v2"]
    ci = hdr.index("Category")
    prefix_to_cat = {"algebra": "Algebra", "combinatorics": "Combinatorics", "geometry": "Geometry",
                     "number_theory": "Number theory"}
    exc = []
    for r in body:
        prefix = r[0].rsplit("-", 1)[0].replace("imo-bench-", "")
        if len(r) != len(hdr):
            exc.append({"id": r[0], "category_as_read": r[ci] if len(r) > ci else None,
                        "expected": prefix_to_cat.get(prefix), "problem": "row does not parse (see B1-1)"})
            continue
        if r[ci] not in ANSWER_CATEGORIES or prefix_to_cat.get(prefix) != r[ci]:
            exc.append({"id": r[0], "category": r[ci], "expected": prefix_to_cat.get(prefix)})
    checks.append(check("B2-3:answerbench_v2", "AnswerBench v2: Category is one of the four and agrees "
                        "with the ID prefix", len(body), exc))
    for key in ("answerbench_v2", "proofbench_v2", "leanproofbench_v2"):
        hdr, body, _ = data[key]
        exc = []
        for r in body:
            if len(r) != len(hdr):
                continue
            for col in ("Problem", "Short Answer"):
                if col in hdr:
                    issues = balanced(r[hdr.index(col)])
                    if issues:
                        exc.append({"id": r[0], "field": col, "issues": issues})
        checks.append(check(f"B2-4:{key}", f"{key}: $ and braces balanced in Problem and Short Answer "
                            "(descriptive; each exception read by hand)", len(body), exc))

    # ---------------- B3 cross-file consistency
    def by_id(key):
        hdr, body, _ = data[key]
        return hdr, {r[0]: r for r in body if len(r) == len(hdr)}
    h2, pb2 = by_id("proofbench_v2")
    h1, pb1 = by_id("proofbench_v1")
    hl, lp2 = by_id("leanproofbench_v2")
    exc = []
    if set(pb2) != set(lp2):
        exc.append({"id": "id-sets", "only_in_proofbench": sorted(set(pb2) - set(lp2)),
                    "only_in_leanproofbench": sorted(set(lp2) - set(pb2))})
    shared = [c for c in h2 if c in hl]
    textdiff = {}
    for pid in sorted(set(pb2) & set(lp2)):
        cols = [c for c in shared if pb2[pid][h2.index(c)] != lp2[pid][hl.index(c)]]
        if cols:
            textdiff[pid] = cols
    readme = manifest.path(README).read_text(encoding="utf-8")
    for pid, cols in textdiff.items():
        if pid not in readme:
            exc.append({"id": pid, "differs_in": cols, "named_in_readme": False})
    checks.append(check("B3-1", "ProofBench v2 vs LeanProofBench v2: same IDs; shared fields differ only "
                        "for IDs the README names", len(pb2), exc,
                        note=f"Differences found: {textdiff} (all named in the README unless listed as exceptions)"))
    hg, gb = by_id("gradingbench")
    pi, ti = hg.index("Problem ID"), hg.index("Problem")
    exc = [{"id": g, "problem_id": r[pi]} for g, r in gb.items() if r[pi] not in pb2]
    checks.append(check("B3-2", "Every GradingBench Problem ID exists in ProofBench", len(gb), exc))
    v1 = sum(1 for r in gb.values() if r[pi] in pb1 and r[ti] == pb1[r[pi]][h1.index("Problem")])
    v2 = sum(1 for r in gb.values() if r[pi] in pb2 and r[ti] == pb2[r[pi]][h2.index("Problem")])
    neither = [{"id": g, "problem_id": r[pi]} for g, r in gb.items()
               if not (r[pi] in pb1 and r[ti] == pb1[r[pi]][h1.index("Problem")])
               and not (r[pi] in pb2 and r[ti] == pb2[r[pi]][h2.index("Problem")])]
    matters = Counter(r[pi] for r in gb.values() if r[pi] in pb1 and r[pi] in pb2
                      and pb1[r[pi]][h1.index("Problem")] != pb2[r[pi]][h2.index("Problem")])
    checks.append(check("B3-3", "GradingBench problem text equals ProofBench v1 or v2", len(gb), neither,
                        note=f"Equal to ProofBench v1 text: {v1} of {len(gb)}; equal to v2 text: {v2}. "
                             f"Rows whose problem text differs between v1 and v2 (the version matters): "
                             f"{dict(matters)}"))
    b33 = {"equal_v1": v1, "equal_v2": v2, "rows_where_version_matters": dict(matters)}

    # ---------------- B4 grading points / rewards
    pc, rc = hg.index("Points"), hg.index("Reward")
    exc, pairs = [], Counter()
    for g, r in gb.items():
        try:
            p = int(r[pc])
        except ValueError:
            exc.append({"id": g, "points": r[pc], "problem": "not an integer"})
            continue
        if not 0 <= p <= 7:
            exc.append({"id": g, "points": p, "problem": "outside 0-7"})
        pairs[(p, r[rc])] += 1
    by_points = {}
    for (p, rw), n in pairs.items():
        by_points.setdefault(p, set()).add(rw)
    for p, rws in by_points.items():
        if len(rws) > 1:
            exc.append({"id": f"points={p}", "rewards": sorted(rws), "problem": "one points value, several rewards"})
    observed = {p: sorted(r)[0] for p, r in by_points.items() if len(r) == 1}
    checks.append(check("B4-1", "GradingBench: points are integers 0-7 and each points value maps to "
                        "exactly one reward", len(gb), exc,
                        note=f"Observed mapping: {dict(sorted(observed.items()))}; counts: "
                             f"{ {f'{p}->{r}': n for (p, r), n in sorted(pairs.items())} }"))

    # ---------------- B5 version diffs and regressions
    def diff(old, new):
        ho, do = by_id(old)
        hn, dn = by_id(new)
        ids_old = {r[0] for r in data[old][1] if r}
        ids_new = {r[0] for r in data[new][1] if r}
        common = [c for c in hn if c in ho]
        changed = sorted(i for i in set(do) & set(dn)
                         if any(do[i][ho.index(c)] != dn[i][hn.index(c)] for c in common))
        unparsed = sorted((ids_old & ids_new) - (set(do) & set(dn)))
        return changed, sorted(ids_old - ids_new), sorted(ids_new - ids_old), unparsed
    diffs = {}
    for fam_ in ("answerbench", "proofbench", "leanproofbench"):
        ch, gone, new, unp = diff(f"{fam_}_v1", f"{fam_}_v2")
        diffs[fam_] = {"changed": ch, "removed": gone, "added": new, "not_comparable_unparseable": unp}
    reg = []
    for fam_ in ("answerbench", "proofbench", "leanproofbench"):
        h_old, b_old, _ = data[f"{fam_}_v1"]
        h_new, b_new, _ = data[f"{fam_}_v2"]
        ok_old = {r[0] for r in b_old if len(r) == len(h_old)}
        bad_new = {r[0]: len(r) for r in b_new if len(r) != len(h_new)}
        for i, nf in sorted(bad_new.items()):
            if i in ok_old:
                reg.append({"id": i, "file": f"{fam_}_v2", "fields_in_v2": nf, "fields_in_v1": len(h_old)})
    checks.append(check("B5-4", "Regressions: rows that parse in the deprecated file but not in the current one",
                        sum(len(data[f'{f}_v2'][1]) for f in ("answerbench", "proofbench", "leanproofbench")), reg))

    # ---------------- claims from the README
    def rq(text):
        return text if text in readme else None
    n_ab, n_pb, n_gb = len(data["answerbench_v2"][1]), len(data["proofbench_v2"][1]), len(data["gradingbench"][1])
    q = "400 challenging short-answer problems"
    claims_out.append(claim("B-C1", SRC, q, "IMO-AnswerBench has 400 problems",
                            "matches" if n_ab == 400 else "mismatch",
                            f"answerbench_v2.csv has {n_ab} data rows by line count of the CSV reader; "
                            f"{sum(1 for r in data['answerbench_v2'][1] if len(r) == len(data['answerbench_v2'][0]))} "
                            "of them parse into the header's fields",
                            {"rows": n_ab}))
    claims_out.append(claim("B-C2", SRC, "60 proof-based problems", "IMO-ProofBench has 60 problems",
                            "matches" if n_pb == 60 else "mismatch", f"proofbench_v2.csv has {n_pb} rows", {"rows": n_pb}))
    claims_out.append(claim("B-C3", SRC, "1000 human gradings", "IMO-GradingBench has 1,000 gradings",
                            "matches" if n_gb == 1000 else "mismatch", f"gradingbench.csv has {n_gb} rows", {"rows": n_gb}))
    pbch = diffs["proofbench"]["changed"]
    claims_out.append(claim("B-C4", SRC, "to fix a typo in PB-Advanced-022",
                            "ProofBench v2 changed only PB-Advanced-022",
                            "matches" if pbch == ["PB-Advanced-022"] else "mismatch",
                            f"IDs whose fields differ between proofbench.csv and proofbench_v2.csv: {pbch}",
                            {"changed": pbch}))
    abch = diffs["answerbench"]
    claims_out.append(claim("B-C5", SRC, "to fix some problems that had ambiguous problem statements or incorrect answers",
                            "AnswerBench v2 changed some problems' statements or answers",
                            "matches" if abch["changed"] and not abch["removed"] and not abch["added"] else "mismatch",
                            f"{len(abch['changed'])} IDs changed, {len(abch['removed'])} removed, {len(abch['added'])} added; "
                            f"{len(abch['not_comparable_unparseable'])} could not be compared because the row does not parse "
                            f"in one version ({', '.join(abch['not_comparable_unparseable']) or 'none'}; see B1-1 and B5-4)",
                            abch))
    lpch = diffs["leanproofbench"]
    claims_out.append(claim("B-C6", SRC, "to fix incorrect formalizations",
                            "LeanProofBench v2 changed some formalizations",
                            "matches" if lpch["changed"] else "mismatch",
                            f"{len(lpch['changed'])} IDs changed between lean_proof_bench.csv and v2",
                            lpch))
    q = "PB-Basic-028 and"
    lp_changed_pb = [i for i in ("PB-Basic-028", "PB-Advanced-010") if i in diffs["leanproofbench"]["changed"]]
    pb_changed_geo = [i for i in ("PB-Basic-028", "PB-Advanced-010") if i in diffs["proofbench"]["changed"]]
    claims_out.append(claim("B-C7", SRC, "have updated their problem descriptions accordingly in the new CSV file",
                            "The new CSV file updates the statements of PB-Basic-028 and PB-Advanced-010",
                            "matches" if len(lp_changed_pb) == 2 else "mismatch",
                            f"Updated in lean_proof_bench_v2.csv: {lp_changed_pb}. Changed in proofbench_v2.csv: "
                            f"{pb_changed_geo or 'neither'}. So ProofBench v2 still carries the original wording of these two "
                            f"problems; only LeanProofBench v2 has the updated wording (the README calls the original "
                            "readable enough for humans).", {"leanproofbench_v2": lp_changed_pb, "proofbench_v2": pb_changed_geo}))
    claims_out.append(claim("B-C8", SRC, "IMO-GradingBench: A dataset of 1000 human gradings",
                            "Which ProofBench version GradingBench's problem text follows",
                            "not_comparable", f"GradingBench text equals ProofBench v1 in {v1} of {n_gb} rows and v2 in "
                            f"{v2}. For {sum(matters.values())} rows ({', '.join(sorted(matters))}) the two versions "
                            "differ, so the version matters; the README does not say which version GradingBench uses.",
                            b33, condition="proofbench_version_not_stated"))

    results = {"module": "imobench", "inputs": {k: manifest.load().get("files", {}).get(v, {}).get("sha256")
                                                for k, v in list(FILES.items()) + [("README", README)]},
               "checks": checks, "claims": claims_out, "version_diffs": diffs}
    digest = write_results(manifest.RESULTS / "imobench" / "results.json", results)
    n_exc = sum(1 for c in checks if c["verdict"] != "pass")
    print(f"imobench: {len(checks)} checks, {n_exc} with exceptions; {len(claims_out)} claims; results hash {digest[:16]}")
    for c in checks:
        if c["verdict"] != "pass":
            print(f"  {c['id']}: {c['n_exceptions']} exception(s) {c['exceptions'][:2]}")
    for c in claims_out:
        print(f"  {c['id']}: {c['verdict']}")
    return 0
