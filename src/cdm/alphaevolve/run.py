"""Module M3: the AlphaEvolve problem repository (google-deepmind/alphaevolve_repository_of_problems).

See docs/SPEC_V2.md (M3) and PREREGISTRATION.md (v2, addendum v2.1).
"""
from __future__ import annotations

import io
import json
import re
import tarfile
from decimal import Decimal
from pathlib import Path

import yaml

from .. import manifest
from ..receipts import write_results
from ..verdicts import check, claim
from . import pages as P

REPO = "alphaevolve-problems"
RESULTS_REPO = "alphaevolve-results"
PAPER = "docs/alphaevolve_paper_v3_src.tgz"
REPO_URL = "https://github.com/google-deepmind/alphaevolve_repository_of_problems"
LABELS = ("world_record", "former_record", "worse_than_record", "matched_optimal")
SELF_LINK = re.compile(r"(?:github\.com|colab\.research\.google\.com/github)/google-deepmind/"
                       r"(alphaevolve_repository_of_problems|alphaevolve_results)/blob/([^/]+)/([^\"#?\s<>]+)")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def paper_text() -> str:
    with tarfile.open(manifest.path(PAPER)) as tf:
        parts = []
        for name in ("main_body.tex", "appendix.tex"):
            parts.append(tf.extractfile(name).read().decode("utf-8"))
    return "\n".join(parts)


def num(v):
    """A number from a transcribed value: a plain decimal, or a closed form; None for asymptotic expressions."""
    if v is None:
        return None
    s = str(v).strip().strip("$")
    if re.fullmatch(r"[-+]?\d+(\.\d+)?", s):
        return Decimal(s)
    if re.search(r"[a-zA-Z]", re.sub(r"\\(pi|sqrt|frac|log|ln)", "", s)):
        return None
    x = P.latex_to_sympy(s)
    return Decimal(str(x.evalf(30))) if x is not None else None


def _digits(v) -> int:
    s = str(v).strip().strip("$")
    # an integer or a closed form is exact, so the other number's precision decides
    return len(s.split(".")[1]) if re.fullmatch(r"[-+]?\d+\.\d+", s) else 12


def compare(a, b, better: str, da: int, db: int) -> int:
    """+1 if a is strictly better than b, 0 if equal at the precision of the less precise, -1 if worse."""
    d = min(da, db)
    q = Decimal(1).scaleb(-d)
    if a.quantize(q) == b.quantize(q):
        return 0
    return (1 if a < b else -1) if better == "smaller" else (1 if a > b else -1)


def implied_label(ev: dict, table_later: list) -> tuple[str | None, str, str]:
    """(label, basis, explanation) from the paper evidence (and later page-table rows), per addendum v2.1."""
    better = ev.get("better")
    ae = [(num(x["value"]), _digits(x["value"]), x["value"]) for x in ev.get("alphaevolve") or []]
    ae = [x for x in ae if x[0] is not None]
    prior = ev.get("prior_best") or {}
    pv = num(prior.get("value"))
    opt = ev.get("known_optimum") or {}
    ov = num(opt.get("value"))
    later = [(num(x["value"]), _digits(x["value"]), x["value"], x.get("by", "")) for x in ev.get("later_results") or []]
    later = [x for x in later if x[0] is not None] + table_later
    says = ev.get("paper_says")
    if ae and better in ("smaller", "larger") and (pv is not None or ov is not None):
        best = ae[0]
        for x in ae[1:]:
            if compare(x[0], best[0], better, x[1], best[1]) > 0:
                best = x
        if ov is not None and compare(best[0], ov, better, best[1], _digits(opt["value"])) == 0:
            return "matched_optimal", "numbers", f"AlphaEvolve {best[2]} equals the stated optimum {opt['value']}"
        ref, rd, rv = (pv, _digits(prior["value"]), prior["value"]) if pv is not None else \
            (ov, _digits(opt["value"]), opt["value"])
        c = compare(best[0], ref, better, best[1], rd)
        if c < 0:
            return "worse_than_record", "numbers", f"AlphaEvolve's best {best[2]} vs prior {rv} ({better} is better)"
        if c == 0:
            return "matched (no label for this)", "numbers", f"AlphaEvolve's best {best[2]} equals prior {rv}"
        beaten = [x for x in later if compare(x[0], best[0], better, x[1], best[1]) > 0]
        if beaten:
            return "former_record", "numbers", f"AlphaEvolve's best {best[2]} beat prior {rv}; later {beaten[0][2]} " \
                                               f"({beaten[0][3]}) is better"
        return "world_record", "numbers", f"AlphaEvolve's best {best[2]} beats prior {rv}; no later result is better"
    mapping = {"improved": "world_record", "matched_known_optimal": "matched_optimal", "worse": "worse_than_record",
               "matched": "matched (no label for this)"}
    if says in mapping:
        lab = mapping[says]
        if lab == "world_record" and later:
            lab = "former_record or world_record (later result, not numerically comparable)"
        return lab, "paper's words", f"paper_says={says}: {_norm(ev.get('paper_says_quote', ''))[:160]}"
    return None, "none", "the paper gives no numeric comparison"


def run() -> int:
    root = manifest.path(REPO)
    manifest.verify_present([REPO, PAPER])
    status = json.loads((root / "status.json").read_text(encoding="utf-8"))
    label_of = {n: k for k, v in status.items() for n in v}
    page_files = sorted((root / "problems").glob("*.html"), key=lambda p: int(p.stem) if p.stem.isdigit() else 10**9)
    pages = {int(p.stem): P.read_page(p) for p in page_files if p.stem.isdigit()}
    readme = (root / "README.md").read_text(encoding="utf-8")
    m = re.search(r"contains (\d+) mathematical problems", readme)
    stated_n = int(m.group(1)) if m else None
    checks, claims_out = [], []

    # AE-1 pages
    exc = []
    for n in range(1, (stated_n or 0) + 1):
        if n not in pages:
            exc.append({"id": n, "problem": "page missing"})
    for n, pg in pages.items():
        t = pg["fields"].get("title", "")
        if not pg["has_problem_data"]:
            exc.append({"id": n, "problem": "no problemData object"})
        elif not t.startswith(f"{n}."):
            exc.append({"id": n, "problem": f"title does not start with '{n}.'", "title": t})
    extra = sorted(n for n in pages if stated_n and n > stated_n)
    for n in extra:
        t = pages[n]["fields"].get("title", "")
        dup = [k for k in pages if k != n and _norm(re.sub(r"^\d+\.", "", pages[k]["fields"].get("title", ""))) ==
               _norm(re.sub(r"^\d+\.", "", t))]
        same_statement = [k for k in dup if _norm(pages[k]["fields"].get("statement", "")) ==
                          _norm(pages[n]["fields"].get("statement", ""))]
        exc.append({"id": n, "problem": f"page beyond the README's {stated_n} problems", "title": t,
                    "same_title_as": dup, "same_statement_as": same_statement})
    for n in sorted(label_of):
        if n not in pages:
            exc.append({"id": n, "problem": "status.json lists a problem with no page"})
    checks.append(check("AE-1", f"Pages 1..{stated_n} exist (README: '{stated_n} mathematical problems'), each title "
                        "starts with its number, and every status.json ID has a page", len(pages), exc,
                        note=f"{len(pages)} pages; {sum(len(v) for v in status.values())} status labels: "
                             f"{ {k: len(v) for k, v in status.items()} }"))

    # AE-5 table structure
    exc = []
    for n, pg in pages.items():
        frag = pg["fields"].get("statement", "") + pg["fields"].get("comments", "")
        for prob in P.lint_html(frag):
            exc.append({"id": n, "problem": prob})
    checks.append(check("AE-5", "Tables are well formed (<tr> closes before the next opens; tables close)",
                        len(pages), exc))

    # AE-2a status labels against the page's own bounds table
    exc, table_rows_by_n, n_tables = [], {}, 0
    for n, pg in pages.items():
        frag = pg["fields"].get("statement", "") + pg["fields"].get("comments", "")
        tables = P.parse_tables(frag)
        if not tables:
            continue
        n_tables += 1
        lab = label_of.get(n)
        verdicts = []
        for t in tables:
            ae = [r for r in t["rows"] if P.is_alphaevolve(r["source"])]
            if not ae or not t["better"]:
                continue
            rows = [(P.decimal_in(r["bound_tex"]), _digits(str(P.decimal_in(r["bound_tex"]))), r) for r in t["rows"]]
            rows = [x for x in rows if x[0] is not None]
            aer = [x for x in rows if P.is_alphaevolve(x[2]["source"])]
            best = aer[0]
            for x in aer[1:]:
                if compare(x[0], best[0], t["better"], x[1], best[1]) > 0:
                    best = x
            others = [x for x in rows if not P.is_alphaevolve(x[2]["source"])]
            better_rows = [x for x in others if compare(x[0], best[0], t["better"], x[1], best[1]) > 0]
            ae_date = P.parse_date(best[2]["date"])
            table_rows_by_n.setdefault(n, []).extend(
                (x[0], x[1], str(x[2]["bound_tex"]), f"{x[2]['source']} ({x[2]['date']}, page table)")
                for x in others if P.parse_date(x[2]["date"]) and ae_date and P.parse_date(x[2]["date"]) > ae_date)
            if not better_rows:
                implied = "world_record"
            else:
                earlier = [x for x in better_rows if P.parse_date(x[2]["date"]) is None or ae_date is None
                           or P.parse_date(x[2]["date"]) <= ae_date]
                implied = "worse_than_record" if earlier else "former_record"
                if lab == "worse_than_record":
                    implied = "worse_than_record"  # also holds whenever some row is strictly better
            verdicts.append({"table": t["caption"], "alphaevolve_best": best[2]["bound_tex"],
                             "alphaevolve_date": best[2]["date"], "implied": implied,
                             "better_rows": [f"{x[2]['bound_tex']} {x[2]['source']} ({x[2]['date']})" for x in better_rows]})
        if not verdicts or lab is None:
            continue
        implied = {v["implied"] for v in verdicts}
        if len(implied) > 1:
            exc.append({"id": n, "label": lab, "verdict": "not_checkable", "reason": "tables disagree", "tables": verdicts})
        elif lab not in implied:
            exc.append({"id": n, "label": lab, "implied_by_page_table": implied.pop(), "tables": verdicts,
                        "status_json_last_changed": "2025-11-13"})
    checks.append(check("AE-2a", "status.json label agrees with the page's own bounds table (AlphaEvolve rows cite "
                        "Georgiev-Gómez-Serrano-Tao-Wagner)", n_tables, exc,
                        note=f"{n_tables} of {len(pages)} pages carry a bounds table"))

    # AE-2b status labels against the paper (transcription blind to status.json; quotes verified)
    ev_list = yaml.safe_load((manifest.ROOT / "claims" / "alphaevolve_paper_evidence.yaml").read_text(encoding="utf-8"))
    src = _norm(paper_text())
    missing_quotes = []
    for ev in ev_list:
        qs = [x.get("quote") for x in ev.get("alphaevolve") or []] + [x.get("quote") for x in ev.get("later_results") or []]
        qs += [(ev.get("prior_best") or {}).get("quote"), (ev.get("known_optimum") or {}).get("quote"),
               ev.get("paper_says_quote")]
        for q in qs:
            if q and _norm(q) not in src:
                missing_quotes.append({"problem": ev["problem"], "quote": q[:120]})
    if missing_quotes:
        raise SystemExit(f"transcription quotes not found in the pinned paper source: {missing_quotes[:5]}")
    exc, nc, rows2 = [], [], []
    for ev in ev_list:
        n = ev["problem"]
        lab = label_of.get(n)
        implied, basis, why = implied_label(ev, table_rows_by_n.get(n, []))
        row = {"id": n, "label": lab, "implied_by_paper": implied, "basis": basis, "why": why}
        rows2.append(row)
        if lab is None:
            continue
        if implied is None:
            nc.append({**row, "reason": "no numeric comparison in the paper"})
        elif implied.startswith("former_record or world_record"):
            if lab not in ("world_record", "former_record"):
                exc.append(row)
        elif implied != lab:
            exc.append(row)
    labelled = sum(1 for ev in ev_list if label_of.get(ev["problem"]))
    checks.append(check("AE-2b", "status.json label agrees with what the AlphaEvolve paper states about the problem "
                        "(arXiv 2511.02864v3)", labelled, exc,
                        note=f"{labelled} labelled problems; {len(nc)} not comparable (no numeric comparison in the "
                             f"paper); all {sum(1 for _ in ev_list)} transcription records' quotes found verbatim"))

    # AE-3 arithmetic statements (pages and the paper's table cells are both page text here)
    exc, n_ar, n_unparsed = [], 0, 0
    for n, pg in pages.items():
        frag = pg["fields"].get("statement", "") + pg["fields"].get("comments", "")
        for a in P.arithmetic_statements(frag):
            if a["value"] is None:
                n_unparsed += 1
                continue
            n_ar += 1
            ok, detail = P.agrees(a["stated"], a["value"])
            if not ok:
                exc.append({"id": n, "statement": a["text"], "detail": detail})
    checks.append(check("AE-3", "Arithmetic statements '<closed form> = <decimal>' on the pages hold (the decimal "
                        "equals the exact value rounded or truncated)", n_ar, exc,
                        note=f"{n_unparsed} statements with a left side that is not a closed form were skipped"))

    # AE-4 links into the two DeepMind repositories
    exc, n_links = [], 0
    roots = {"alphaevolve_repository_of_problems": root, "alphaevolve_results": manifest.path(RESULTS_REPO)}
    for n, pg in pages.items():
        for mm in SELF_LINK.finditer(pg["raw"]):
            repo, branch, rel = mm.group(1), mm.group(2), mm.group(3)
            n_links += 1
            target = roots[repo] / rel
            if not roots[repo].exists():
                continue
            if not target.exists():
                exc.append({"id": n, "link": mm.group(0), "problem": "path does not exist at the pinned commit"})
    checks.append(check("AE-4", "Links into the AlphaEvolve repositories point to files that exist (pinned commits)",
                        n_links, exc))

    # AE-6 notebooks (runs made by `python -m cdm.alphaevolve.notebooks`; mapping written after seeing outputs)
    checks += notebook_check()

    review = {x["problem"]: x for x in yaml.safe_load((manifest.ROOT / "claims" / "alphaevolve_review.yaml")
                                                      .read_text(encoding="utf-8")) or []}
    for c in checks:
        if c["id"] in ("AE-2a", "AE-2b"):
            for e in c["exceptions"]:
                rv = review.get(e["id"])
                e["review"] = {"class": rv["class"], "note": rv["note"]} if rv else {"class": "not_reviewed", "note": ""}
    kept = sorted({e["id"] for c in checks if c["id"] in ("AE-2a", "AE-2b") for e in c["exceptions"]
                   if not e["review"]["class"].startswith("withdrawn")})
    a2a = next(c for c in checks if c["id"] == "AE-2a")
    a2b = next(c for c in checks if c["id"] == "AE-2b")
    claims_out.append(claim("AE-C1", REPO_URL + "/blob/main/status.json", "world_record / former_record / "
                            "worse_than_record / matched_optimal",
                            "Each problem's status label reflects the page's bounds and the paper",
                            "mismatch" if kept else "matches",
                            f"Against the page tables: {a2a['n_exceptions']} of {a2a['n_checked']} disagree. Against the "
                            f"paper: {a2b['n_exceptions']} of {a2b['n_checked']} labelled problems. After hand review, "
                            f"{len(kept)} problems keep a disagreement: {kept}. status.json was last changed on "
                            "13 Nov 2025; some page tables were updated after that.",
                            {"kept_after_review": kept,
                             "review": {k: v["class"] for k, v in sorted(review.items())}}))
    results = {"module": "alphaevolve",
               "inputs": {k: v.get("commit") or v.get("sha256") for k, v in manifest.load().get("files", {}).items()
                          if k in (REPO, RESULTS_REPO, PAPER)},
               "checks": checks, "claims": claims_out, "paper_rows": rows2, "not_comparable": nc,
               "attribution": "AlphaEvolve problem repository and results (Google DeepMind, Apache-2.0); Georgiev, "
                              "Gómez-Serrano, Tao, Wagner, Mathematical exploration and discovery at scale (arXiv "
                              "2511.02864)."}
    digest = write_results(manifest.RESULTS / "alphaevolve" / "results.json", results)
    print(f"alphaevolve: {len(checks)} checks; results hash {digest[:16]}")
    for c in checks:
        print(f"  {c['id']}: {c['verdict']} n={c['n_checked']} exc={c['n_exceptions']}  {c['note'][:150]}")
    return 0


def notebook_check():
    """AE-6 (re-runs against the paper), AE-6a (cells that cannot run in any Python), AE-7 (section headings)."""
    runs_path = manifest.DATA / "derived" / "alphaevolve_runs" / "runs.json"
    map_path = manifest.ROOT / "claims" / "alphaevolve_notebook_map.yaml"
    if not runs_path.exists():
        return []
    runs = json.loads(runs_path.read_text(encoding="utf-8"))
    mapping = yaml.safe_load(map_path.read_text(encoding="utf-8")) if map_path.exists() else []
    by_nb = {m["notebook"]: m for m in mapping or []}
    exc, counts, nc = [], {}, []
    for r in runs:
        m = by_nb.get(r["notebook"]) or {"verdict": "not_checkable",
                                          "reason": "no value printed or displayed that corresponds to a paper claim "
                                                    "(the notebook shows prompts, verification code and programs)"}
        counts[m["verdict"]] = counts.get(m["verdict"], 0) + 1
        if m["verdict"] == "mismatch":
            exc.append({"id": r["notebook"], "run": r["status"], "printed": m.get("printed"),
                        "claimed": m.get("claimed"), "note": m.get("note")})
        elif m["verdict"] == "not_checkable":
            nc.append({"id": r["notebook"], "reason": m.get("reason")})
    out = [check("AE-6", "Notebook re-runs show the values the paper states for AlphaEvolve (CPU, no network, 900 s)",
                 len(runs), exc, note=f"{len(runs)} notebooks run; verdicts {counts}; matches and reasons for "
                 "not_checkable in claims/alphaevolve_notebook_map.yaml")]
    # AE-6a: defects independent of the environment
    root = manifest.path(REPO)
    exc = []
    for r in runs:
        for se in r.get("syntax_errors", []):
            exc.append({"id": r["notebook"], "cell": se["cell"], "problem": f"does not parse: {se['error']} "
                        f"(line {se['line']}: {se['text'][:80]})"})
    for nbp in sorted((root / "experiments").rglob("*.ipynb")):
        nb = json.loads(nbp.read_text(encoding="utf-8"))
        for i, c in enumerate(x for x in nb.get("cells", []) if x.get("cell_type") == "code"):
            src = "".join(c.get("source", []))
            for mm in re.finditer(r"from collections\.abc import ([^\n]+)", src):
                bad = [n.strip() for n in mm.group(1).replace("(", "").replace(")", "").split(",")
                       if n.strip() in ("Any", "Tuple", "List", "Dict", "Optional", "Union")]
                if bad:
                    exc.append({"id": nbp.relative_to(root).as_posix(), "cell": i,
                                "problem": f"imports {bad} from collections.abc, which never defined them (ImportError "
                                           "in every Python version)"})
    out.append(check("AE-6a", "Code cells parse and their imports exist in any Python version", len(runs), exc,
                     note="environment-independent defects only; missing third-party packages are not counted"))
    # AE-7: '## N. Title' headings in notebooks name the right problem page
    titles = {}
    for p in (root / "problems").glob("*.html"):
        if p.stem.isdigit():
            t = P.read_page(p)["fields"].get("title", "")
            titles[int(p.stem)] = _norm(re.sub(r"^\d+\.\s*", "", t)).lower()
    exc, n_h = [], 0
    for nbp in sorted((root / "experiments").rglob("*.ipynb")):
        nb = json.loads(nbp.read_text(encoding="utf-8"))
        for c in nb.get("cells", []):
            if c.get("cell_type") != "markdown":
                continue
            for line in "".join(c.get("source", [])).splitlines():
                hm = re.match(r"#+\s*(\d+)\.\s*(.+)$", line.strip())
                if not hm:
                    continue
                n_h += 1
                n, title = int(hm.group(1)), _norm(hm.group(2)).lower()
                same = [k for k, v in titles.items() if v == title or v.replace("$", "") == title.replace("$", "")]
                if titles.get(n) not in (title,) and same and n not in same:
                    exc.append({"id": nbp.relative_to(root).as_posix(), "heading": line.strip()[:80],
                                "page_with_this_title": same})
    out.append(check("AE-7", "Notebook section headings '## N. Title' use the number of the page with that title",
                     n_h, exc))
    return out
