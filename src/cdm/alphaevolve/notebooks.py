"""AE-6 part 1: run every notebook's code cells in a fresh subprocess and keep what they print.

Rules (PREREGISTRATION addendum v2.1): all code cells in order, one subprocess per notebook, shell and magic
lines skipped, no network (proxy variables removed), a temporary copy of the notebook's folder as the working
directory, MPLBACKEND=Agg, timeout 900 s. A failing cell is recorded and the next cell still runs.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .. import manifest

TIMEOUT = 900
MARK = "@@CDM-CELL"
PROLOGUE = f'''
import sys, traceback
try:
    from IPython.display import display
except Exception:
    display = print
__failed = []
def __run(i, path, tag="START"):
    print("\\n{MARK} %d %s" % (i, tag), flush=True)
    t = __import__("time").time()
    try:
        __src = open(path, encoding="utf-8").read()
        __tree = __import__("ast").parse(__src, path)
        __last = __tree.body.pop() if __tree.body and isinstance(__tree.body[-1], __import__("ast").Expr) else None
        exec(compile(__tree, path, "exec"), globals())
        if __last is not None:  # like Jupyter: show the value of a final expression
            __v = eval(compile(__import__("ast").Expression(__last.value), path, "eval"), globals())
            if __v is not None:
                print("@@CDM-DISPLAY", repr(__v)[:2000], flush=True)
        print("\\n{MARK} %d OK %.2fs" % (i, __import__("time").time() - t), flush=True)
        return True
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt):
            raise
        print("\\n{MARK} %d ERROR %s: %s" % (i, type(e).__name__, str(e)[:300]), flush=True)
        traceback.print_exc(limit=3, file=sys.stdout)
        return False
'''


def _clean(src: str) -> str:
    out = []
    for line in src.splitlines():
        s = line.lstrip()
        if s.startswith(("!", "%")) or re.match(r"(pip|apt-get|apt) install\b", s):
            out.append(line[: len(line) - len(s)] + "pass  # cdm: skipped shell/magic line")
        else:
            out.append(line)
    return "\n".join(out)


def code_cells(nb_path: Path) -> list:
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    return [_clean("".join(c.get("source", []))) for c in nb.get("cells", []) if c.get("cell_type") == "code"]


def build_script(cells: list, cell_dir: Path) -> str:
    """Cells are written to real files (numba's cache needs a source file). After the in-order pass, each cell that
    failed is retried once (a reader who runs a later definition cell first); retries are reported separately."""
    parts = [PROLOGUE]
    for i, src in enumerate(cells):
        f = cell_dir / f"cell_{i:03d}.py"
        f.write_text(src, encoding="utf-8")
        parts.append(f"if not __run({i}, {str(f)!r}): __failed.append(({i}, {str(f)!r}))")
    parts.append(f'print("\\n{MARK} RETRY-PASS", flush=True)')
    parts.append("for __i, __f in list(__failed): __run(__i, __f, 'RETRY')")
    return "\n".join(parts) + "\n"


def run_one(nb_path: Path, out_dir: Path, python: str) -> dict:
    base = manifest.path("alphaevolve-problems")
    rel = nb_path.relative_to(base).as_posix() if base in nb_path.parents else \
        "alphaevolve_results/" + nb_path.relative_to(nb_path.parents[0]).as_posix()
    log = out_dir / (rel.replace("/", "__") + ".log")
    cells = code_cells(nb_path)
    ncells = len(cells)
    syntax = []
    for i, src in enumerate(cells):
        try:
            compile(src, f"<cell {i}>", "exec")
        except SyntaxError as e:
            syntax.append({"cell": i, "line": e.lineno, "error": e.msg,
                           "text": (src.splitlines()[e.lineno - 1].strip() if e.lineno and e.lineno <= len(src.splitlines()) else "")})
    env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
    env.update(MPLBACKEND="Agg", PLOTLY_RENDERER="json", PYTHONHASHSEED="0", NUMBA_CACHE_DIR="/tmp/cdm-numba")
    with tempfile.TemporaryDirectory(prefix="cdm-nb-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(nb_path.parent, work)
        cell_dir = Path(tmp) / "cells"
        cell_dir.mkdir()
        (Path(tmp) / "run_notebook.py").write_text(build_script(cells, cell_dir), encoding="utf-8")
        t0 = time.time()
        status = "finished"
        with open(log, "w", encoding="utf-8") as fh:
            try:
                subprocess.run([python, "-u", str(Path(tmp) / "run_notebook.py")], cwd=work, env=env, stdout=fh,
                               stderr=subprocess.STDOUT, timeout=TIMEOUT, check=False)
            except subprocess.TimeoutExpired:
                status = "timeout"
        dt = round(time.time() - t0, 1)
    text = log.read_text(encoding="utf-8", errors="replace")
    first, retry = (text.split(f"{MARK} RETRY-PASS") + [""])[:2]
    marks = lambda t, w: [ln[len(MARK) + 1:] for ln in t.splitlines() if ln.startswith(MARK) and f" {w} " in ln]
    return {"notebook": rel, "status": status, "seconds": dt, "code_cells": ncells,
            "cells_ok_in_order": len(marks(first, "OK")), "cells_error_in_order": marks(first, "ERROR"),
            "retried_ok": len(marks(retry, "OK")), "retried_error": marks(retry, "ERROR"),
            "syntax_errors": syntax, "log": log.name}


def run_all(workers: int = 4, python: str | None = None, only: str | None = None) -> list:
    python = python or os.environ.get("CDM_NB_PYTHON", sys.executable)
    root = manifest.path("alphaevolve-problems")
    out_dir = manifest.DATA / "derived" / "alphaevolve_runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    nbs = sorted(p for p in (root / "experiments").rglob("*.ipynb") if ".ipynb_checkpoints" not in p.parts)
    extra = manifest.path("alphaevolve-results") / "mathematical_results.ipynb"
    if extra.exists():
        nbs.append(extra)
    if only:
        nbs = [p for p in nbs if only in str(p)]
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(lambda p: run_one(p, out_dir, python), nbs))
    (out_dir / "runs.json").write_text(json.dumps(sorted(res, key=lambda r: r["notebook"]), indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    for r in run_all(workers=int(sys.argv[1]) if len(sys.argv) > 1 else 4,
                     only=sys.argv[2] if len(sys.argv) > 2 else None):
        print(r["status"], r["seconds"], r["cells_ok_in_order"], "/", r["code_cells"], r["notebook"],
              r["cells_error_in_order"][:1], "retry ok", r["retried_ok"])
