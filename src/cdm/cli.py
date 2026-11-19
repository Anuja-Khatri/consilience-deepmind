"""cdm: Consilience Release Check for DeepMind science releases (GNoME, IMO Bench, AlphaEvolve problems,
Formal Conjectures)."""
from __future__ import annotations

import argparse
import sys

from . import manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="cdm", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="download inputs into data/ and verify them against inputs/MANIFEST.json")
    f.add_argument("--only", choices=["gnome", "imobench", "alphaevolve", "git", "mp", "alab"])
    f.add_argument("--refresh", action="store_true", help="record new hashes instead of refusing")
    c = sub.add_parser("check", help="run one module's checks")
    c.add_argument("module", choices=["gnome", "imobench", "formal-conjectures", "alphaevolve", "materials"])
    c.add_argument("--cif-limit", type=int, default=None, help="GNoME: check only the first N CIFs (sorted by ID)")
    c.add_argument("--workers", type=int, default=4)
    g = sub.add_parser("gate", help="materials claim gate on any folder of CIFs (novelty vs MP, duplicates, conditions)")
    g.add_argument("folder")
    g.add_argument("--out", default=None)
    g.add_argument("--workers", type=int, default=4)
    sub.add_parser("report", help="write results/REPORT.md and the certificates")
    a = sub.add_parser("all", help="fetch, check both modules, report")
    a.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)
    if args.cmd == "fetch":
        return 2 if manifest.fetch(args.only, args.refresh) else 0
    if args.cmd == "check":
        if args.module == "imobench":
            from .imobench.run import run
            return run()
        if args.module == "formal-conjectures":
            from .formalconj.run import run
            return run()
        if args.module == "alphaevolve":
            from .alphaevolve.run import run
            return run()
        if args.module == "materials":
            from .materials.run import run
            return run(workers=args.workers)
        from .gnome.run import run
        return run(cif_limit=args.cif_limit, workers=args.workers)
    if args.cmd == "gate":
        from .materials.gate import run_gate
        return run_gate(args.folder, args.out, args.workers)
    if args.cmd == "report":
        from .report import write_all
        return write_all()
    if args.cmd == "all":
        if manifest.fetch():
            return 2
        from .imobench.run import run as ri
        from .gnome.run import run as rg
        from .report import write_all
        ri(); rg(workers=args.workers)
        return write_all()
    return 64


if __name__ == "__main__":
    sys.exit(main())
