"""Module M4: Formal Conjectures metadata, and status drift against the Erdős problems database.

See docs/SPEC_V2.md (M4) and PREREGISTRATION.md (v2).
"""
from __future__ import annotations

import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from .. import manifest
from ..receipts import write_results
from ..verdicts import check, claim

REPO = "formal-conjectures"
DB = "erdosproblems"
SOLVED_LIKE = {"proved", "disproved", "solved", "proved (Lean)", "disproved (Lean)", "solved (Lean)"}
OPEN_LIKE = {"open", "open (Lean)"}
CATEGORIES = {"research open", "research solved", "textbook", "API", "test"}
KINDS = {"formal_conjectures", "lean4", "other_system"}
SNAPSHOT = "https://github.com/google-deepmind/formal-conjectures"
DB_URL = "https://github.com/teorth/erdosproblems/blob/main/data/problems.yaml"

DECL = re.compile(
    r"@\[((?:[^\[\]\"]|\"[^\"]*\")*)\]\s*(?:--[^\n]*\n\s*)*"  # attribute block (quotes may hold ]); trailing line comments
    r"((?:(?:private|protected|noncomputable|nonrec|partial|unsafe)\s+)*)"
    r"(theorem|lemma|def|abbrev|instance|structure|example|axiom)\b\s*([^\s:(\[{]*)", re.S)
AMS_LIST = re.compile(r"\|\s*«(\d+)»")


def _split_attrs(text: str) -> list:
    items, cur, q = [], "", False
    for ch in text:
        if ch == '"':
            q = not q
        if ch == "," and not q:
            items.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        items.append(cur.strip())
    return [re.sub(r"\s+", " ", i) for i in items if i]


def _last_docstring(between: str) -> str:
    docs = re.findall(r"/--(.*?)-/", between, flags=re.S)
    return re.sub(r"\s+", " ", docs[-1]).strip() if docs else ""


def parse_file(path: Path, root: Path) -> list:
    text = path.read_text(encoding="utf-8")
    out = []
    prev_end = 0
    for m in DECL.finditer(text):
        attrs = _split_attrs(m.group(1))
        cats, ams, proofs, question = [], [], [], None
        for a in attrs:
            if a.startswith("category "):
                body = a[len("category "):].strip()
                cats.append(body)
            elif a.startswith("AMS"):
                ams += [int(x) for x in a.split()[1:] if x.isdigit()]
            elif a.startswith("formal_proof"):
                pm = re.match(r'formal_proof using (\S+) at "([^"]*)"', a)
                proofs.append({"kind": pm.group(1), "url": pm.group(2)} if pm else {"kind": None, "url": None, "raw": a})
            elif a.startswith("question"):
                question = a
        if not cats and not ams and not proofs:
            prev_end = m.end()
            continue  # not a problem-statement attribute block (e.g. @[simp])
        line = text.count("\n", 0, m.start()) + 1
        between = text[prev_end:m.start()]  # from the previous declaration to this attribute block
        prev_end = m.end()
        out.append({"file": str(path.relative_to(root)), "line": line, "kind": m.group(3), "name": m.group(4),
                    "categories": cats, "ams": sorted(set(ams)), "formal_proofs": proofs, "question": question,
                    "palomar_optout": "formal_proof_palomar false" in between,
                    "docstring": _last_docstring(between)})
    return out


def _last_change(root: Path, rel: str) -> str | None:
    try:
        r = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%cs", "--", rel],
                           capture_output=True, text=True, timeout=30)
        return r.stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def run() -> int:
    root = manifest.path(REPO)
    dbp = manifest.path(DB) / "data" / "problems.yaml"
    manifest.verify_present([REPO, DB])
    ams_valid = {int(x) for x in AMS_LIST.findall((root / "FormalConjecturesUtil/Attributes/AMS.lean").read_text())}
    decls = []
    for p in sorted((root / "FormalConjectures").rglob("*.lean")):
        decls += parse_file(p, root)
    checks, claims_out = [], []

    # FC-1 attribute rules
    exc = []
    for d in decls:
        if len(d["categories"]) != 1:
            exc.append({"id": f"{d['file']}:{d['line']}", "name": d["name"], "problem": f"{len(d['categories'])} category attributes"})
            continue
        cat = d["categories"][0]
        base = cat.replace(", question", "")
        if cat not in CATEGORIES:
            exc.append({"id": f"{d['file']}:{d['line']}", "name": d["name"], "problem": f"unknown category '{cat}'"})
        if cat.startswith("research") and not d["ams"]:
            exc.append({"id": f"{d['file']}:{d['line']}", "name": d["name"], "problem": "research statement without AMS code"})
        if d["question"] and not cat.startswith("research"):
            exc.append({"id": f"{d['file']}:{d['line']}", "name": d["name"], "problem": f"question attribute on '{cat}'"})
        for fp in d["formal_proofs"]:
            if fp.get("kind") not in KINDS:
                exc.append({"id": f"{d['file']}:{d['line']}", "name": d["name"], "problem": f"formal_proof kind {fp.get('kind')!r}"})
    with_cat = [d for d in decls if d["categories"]]
    checks.append(check("FC-1", "Attribute rules: one category from the allowed set; research statements have an "
                        "AMS code; 'question' only on research; formal_proof kind allowed", len(with_cat), exc,
                        note=f"{len(decls)} annotated declarations in {len({d['file'] for d in decls})} files; "
                             f"categories: {dict(Counter(d['categories'][0] if d['categories'] else '(none)' for d in decls).most_common())}"))
    # FC-2 AMS codes
    exc = [{"id": f"{d['file']}:{d['line']}", "name": d["name"], "ams": d["ams"],
            "invalid": [a for a in d["ams"] if a not in ams_valid]} for d in decls if any(a not in ams_valid for a in d["ams"])]
    checks.append(check("FC-2", "AMS codes are MSC2020 top-level classes (the repository's own AMS.lean list)",
                        sum(1 for d in decls if d["ams"]), exc))
    # FC-3 formal_proof links
    exc, pinned, branch, palomar = [], 0, 0, 0
    nproof = 0
    for d in decls:
        for fp in d["formal_proofs"]:
            nproof += 1
            u = fp.get("url") or ""
            rid = f"{d['file']}:{d['line']}"
            if not re.match(r"^https?://[^\s/]+\.[^\s/]+/\S*$", u):
                exc.append({"id": rid, "name": d["name"], "url": u, "problem": "not a URL"})
            elif re.search(r"//(www\.)?example\.(com|org)|github\.com/example/", u):
                exc.append({"id": rid, "name": d["name"], "url": u, "problem": "placeholder URL"})
            if "palomar-registry.org" in u:
                palomar += 1
            m = re.search(r"github\.com/[^/]+/[^/]+/blob/([^/]+)/", u)
            if m:
                if re.fullmatch(r"[0-9a-f]{40}", m.group(1)):
                    pinned += 1
                else:
                    branch += 1
            cat = d["categories"][0] if d["categories"] else ""
            if cat.startswith("research solved") and "palomar-registry.org" not in u and not d["palomar_optout"]:
                exc.append({"id": rid, "name": d["name"], "url": u,
                            "problem": "research solved with a non-Palomar link and no visible palomar opt-out"})
    checks.append(check("FC-3", "formal_proof links: valid URL, no placeholders; research-solved links are Palomar "
                        "entries or opted out", nproof, exc,
                        note=f"Palomar links: {palomar}; GitHub links pinned to a commit: {pinned}; following a "
                             f"branch: {branch} (descriptive). The repository's own linter enforces the Palomar rule at "
                             "build time; exceptions here may be test files or parser limits and are checked by hand"))

    # Erdős problems
    db = yaml.safe_load(dbp.read_text(encoding="utf-8"))
    dbmap = {str(x["number"]): x for x in db}
    files = {}
    for p in sorted((root / "FormalConjectures" / "ErdosProblems").glob("*.lean")):
        if p.stem.isdigit():
            files[p.stem] = p
    by_num = defaultdict(list)
    for d in decls:
        m = re.match(r"FormalConjectures/ErdosProblems/(\d+)\.lean$", d["file"])
        if m:
            by_num[m.group(1)].append(d)
    # FC-4 reference links
    exc = []
    for n, p in files.items():
        txt = p.read_text(encoding="utf-8")
        head = txt[:txt.find("namespace")] if "namespace" in txt else txt[:3000]
        refs = sorted(set(re.findall(r"erdosproblems\.com/(?:forum/thread/)?(\d+)", head)))
        if refs and n not in refs:
            exc.append({"id": f"ErdosProblems/{n}.lean", "links_in_header": refs})
        if not refs:
            exc.append({"id": f"ErdosProblems/{n}.lean", "links_in_header": [], "problem": "no erdosproblems.com link in the header"})
    checks.append(check("FC-4", "Each ErdosProblems/N.lean header links to erdosproblems.com/N", len(files), exc))

    # FC-5 status drift, FC-6 formal-proof drift
    rows, mism, nc, fpd = [], [], [], []
    for n, p in sorted(files.items(), key=lambda kv: int(kv[0])):
        rel = str(p.relative_to(root))
        ds = [d for d in by_num.get(n, []) if d["categories"] and d["categories"][0].startswith("research")]
        main = [d for d in ds if d["name"].split(".")[-1] == f"erdos_{n}" or d["name"] == f"erdos_{n}"]
        use = main or [d for d in ds if re.fullmatch(rf"(Erdos{n}\.)?erdos_{n}(\..*|_.*)?", d["name"])]
        if not use:
            nc.append({"id": n, "reason": "no research statement named erdos_N found"})
            continue
        states = {("open" if d["categories"][0].startswith("research open") else "solved") for d in use}
        file_state = states.pop() if len(states) == 1 else "mixed"
        entry = dbmap.get(n)
        if not entry:
            nc.append({"id": n, "reason": "problem not in the database"})
            continue
        st = entry["status"]["state"]
        db_state = "solved" if st in SOLVED_LIKE else "open" if st in OPEN_LIKE else "other"
        row = {"id": n, "file_state": file_state, "db_state": st, "db_last_update": str(entry["status"].get("last_update")),
               "file_last_change": _last_change(root, rel), "declarations": [d["name"] for d in use],
               "file_formal_proof": sorted({fp.get("url") for d in use for fp in d["formal_proofs"] if fp.get("url")}),
               "file_says": (use[0]["docstring"][:400] if use[0]["docstring"] else ""),
               "basis": "main statement erdos_N" if main else "preregistered fallback (erdos_N... declarations)"}
        rows.append(row)
        if file_state == "mixed" or db_state == "other":
            nc.append({**row, "reason": "mixed statuses in the file" if file_state == "mixed" else f"database state '{st}' has no open/solved mapping"})
        elif file_state != db_state:
            mism.append(row)
        has_fp = any(d["formal_proofs"] for d in main)
        formal = (entry.get("formal_status") or {}).get("state")
        if main and (formal == "Lean" or st.endswith("(Lean)")) and not has_fp:  # FC-6 reads the main statement only
            fpd.append({"id": n, "db_state": st, "db_formal_status": formal, "file_state": file_state})
    # Second method: every FC-5 flag was read by hand (claims/fc5_review.yaml). The review is attached to
    # each flag; flags the review withdraws (the fallback matched variants or parts) do not reach the claim.
    review_path = manifest.ROOT / "claims" / "fc5_review.yaml"
    review = {str(x["problem"]): x for x in (yaml.safe_load(review_path.read_text(encoding="utf-8")) or [])} \
        if review_path.exists() else {}
    for r in mism:
        rv = review.get(r["id"])
        r["review"] = {"class": rv["class"], "note": rv["note"]} if rv else {"class": "not_reviewed", "note": ""}
    kept = [r for r in mism if r["review"]["class"] != "withdrawn_rule_artifact"]
    open_but_solved = [r for r in kept if r["file_state"] == "open"]
    solved_but_open = [r for r in kept if r["file_state"] == "solved"]
    review_counts = dict(Counter(r["review"]["class"] for r in mism).most_common())
    checks.append(check("FC-5", "Erdős status drift: the file's research category agrees with the erdosproblems.com "
                        "database status", len(rows), mism,
                        note=f"compared: {len(rows)} ({sum(r['basis'].startswith('main') for r in rows)} on the main "
                             f"statement erdos_N, the rest on the preregistered fallback); flagged by the preregistered "
                             f"rule: {len(mism)}; not comparable: {len(nc)}. Hand review of every flag: {review_counts}"))
    checks.append(check("FC-6", "Formal-proof drift (descriptive): the database records a Lean proof but the file's main "
                        "statement has no formal_proof link", len(rows), fpd))
    fz = {k for k, v in dbmap.items() if (v.get("formalized") or {}).get("state") == "yes"}
    missing = sorted(fz - set(files), key=int)
    extra = sorted({k for k in files if k in dbmap and (dbmap[k].get("formalized") or {}).get("state") == "no"}, key=int)
    checks.append(check("FC-7", "Coverage: database 'formalized: yes' without a file here, and files whose database "
                        "entry says 'formalized: no' (descriptive)", len(dbmap),
                        [{"id": k, "problem": "database says formalized, no file"} for k in missing] +
                        [{"id": k, "problem": "file exists, database says not formalized"} for k in extra]))
    claims_out.append(claim("FC-C1", SNAPSHOT, "Mark a problem as solved",
                            "Problems whose status changed are re-tagged (CONTRIBUTING.md asks contributors to do this)",
                            "mismatch" if kept else "matches",
                            f"After hand review: {len(solved_but_open)} Erdős files tag the main statement research "
                            f"solved while the database records the problem as open-like, and {len(open_but_solved)} the "
                            f"reverse. These are disagreements between two sources, each with its evidence; most files "
                            f"record a 2026 resolution after the database's last status update. "
                            f"{len(mism) - len(kept)} preregistered flags were withdrawn as rule artifacts; "
                            f"{len(nc)} problems could not be compared (reasons listed).",
                            {"open_but_solved": [r['id'] for r in open_but_solved],
                             "solved_but_open": [r['id'] for r in solved_but_open]}))
    results = {"module": "formal_conjectures",
               "inputs": {k: v.get("commit") or v.get("sha256") for k, v in manifest.load().get("files", {}).items()
                          if k in (REPO, DB)},
               "checks": checks, "claims": claims_out, "not_comparable": nc,
               "attribution": "formal-conjectures (Apache-2.0, Google DeepMind and contributors); erdosproblems "
                              "database (teorth/erdosproblems, Apache-2.0)."}
    digest = write_results(manifest.RESULTS / "formal_conjectures" / "results.json", results)
    print(f"formal_conjectures: {len(checks)} checks; results hash {digest[:16]}")
    for c in checks:
        print(f"  {c['id']}: {c['verdict']} n={c['n_checked']} exc={c['n_exceptions']}  {c['note'][:160]}")
    return 0
