"""Reading the AlphaEvolve problem pages: the problemData object, its HTML tables and its LaTeX numbers."""
from __future__ import annotations

import html
import re
from decimal import Decimal, ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP
from html.parser import HTMLParser
from pathlib import Path

import sympy as sp

FIELD = re.compile(r'(\w+):\s*(?:`((?:[^`\\]|\\.)*)`|"((?:[^"\\]|\\.)*)")', re.S)
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                      "dec"], 1)}


def js_unescape(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            out.append({"n": "\n", "t": "\t", "\\": "\\", "`": "`", '"': '"', "'": "'"}.get(n, n))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def read_page(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    start = text.find("problemData = {")
    end = text.find("};", start)
    block = text[start:end] if start >= 0 else ""
    fields = {}
    for m in FIELD.finditer(block):
        fields.setdefault(m.group(1), js_unescape(m.group(2) if m.group(2) is not None else m.group(3)))
    return {"n": int(path.stem), "raw": text, "fields": fields, "has_problem_data": start >= 0}


# ---------------------------------------------------------------- AE-5: table structure
class TableLint(HTMLParser):
    """Stack check for <table>/<tr>/<td>: a <tr> opened while another is open, a stray </tr>, an unclosed table."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = 0
        self.tr_open = False
        self.problems = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables += 1
        elif tag == "tr":
            if self.tr_open:
                self.problems.append(f"<tr> opened at line {self.getpos()[0]} while the previous <tr> is still open")
            self.tr_open = True

    def handle_endtag(self, tag):
        if tag == "tr":
            if not self.tr_open:
                self.problems.append(f"</tr> at line {self.getpos()[0]} with no open <tr>")
            self.tr_open = False
        elif tag == "table":
            if self.tables == 0:
                self.problems.append(f"</table> at line {self.getpos()[0]} with no open <table>")
            else:
                self.tables -= 1
            if self.tr_open:
                self.problems.append(f"</table> at line {self.getpos()[0]} closes a table with an open <tr>")
                self.tr_open = False

    def close(self):
        super().close()
        if self.tables:
            self.problems.append(f"{self.tables} <table> not closed")


def lint_html(fragment: str) -> list:
    p = TableLint()
    p.feed(fragment)
    p.close()
    return p.problems


# ---------------------------------------------------------------- AE-2a: bounds tables
def _text(cell: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cell))).strip()


def parse_tables(fragment: str) -> list:
    """Lenient: a new <tr> ends the previous row even if it was not closed."""
    tables = []
    for tm in re.finditer(r"<table>(.*?)</table>", fragment, re.S | re.I):
        body = tm.group(1)
        cap = re.search(r"<caption>(.*?)</caption>", body, re.S | re.I)
        caption = _text(cap.group(1)) if cap else ""
        rows = []
        for chunk in re.split(r"<tr[^>]*>", body, flags=re.I)[1:]:
            cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", chunk, re.S | re.I)
            if not cells or re.search(r"<th", chunk, re.I):
                continue
            rows.append({"bound_tex": _text(cells[0]), "source": _text(cells[1]) if len(cells) > 1 else "",
                         "date": _text(cells[2]) if len(cells) > 2 else "",
                         "links": re.findall(r'href="([^"]+)"', chunk, re.I)})
        low = caption.lower()
        direction = "smaller" if "upper bound" in low else "larger" if "lower bound" in low else None
        tables.append({"caption": caption, "better": direction, "rows": rows})
    return tables


def decimal_in(tex: str):
    """The bound a table cell states: the right-hand side if there is an '=', else the last number."""
    t = tex.strip().strip("$")
    if "=" in t:
        t = t.split("=")[-1]
    nums = re.findall(r"\d+\.\d+|\d+", t)
    return Decimal(nums[-1]) if nums else None


def parse_date(s: str):
    """The latest date written in a cell, as (year, month, day); missing parts are 0. None if no year."""
    best = None
    for part in s.split("/"):
        y = re.search(r"(19|20)\d\d", part)
        if not y:
            continue
        mo = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", part, re.I)
        d = re.search(r"\b(\d{1,2})\b", part.replace(y.group(0), ""))
        key = (int(y.group(0)), MONTHS[mo.group(1).lower()] if mo else 0, int(d.group(1)) if d and mo else 0)
        best = key if best is None or key > best else best
    return best


def is_alphaevolve(source: str) -> bool:
    return bool(re.search(r"Georgiev|AlphaEvolve|Novikov", source))


# ---------------------------------------------------------------- AE-3: arithmetic statements
def latex_to_sympy(expr: str):
    """A small converter for closed forms (pi, roots, fractions, powers, logs). None if anything is left over."""
    s = expr.strip()
    s = re.sub(r"\\left|\\right|\\,|\\;|\\!|\\ ", "", s)
    s = s.replace("\\cdot", "*").replace("\\times", "*").replace("{", "(").replace("}", ")")
    for _ in range(5):
        s = re.sub(r"\\frac\(([^()]*)\)\(([^()]*)\)", r"((\1)/(\2))", s)
        s = re.sub(r"\\sqrt\[([^\]]*)\]\(([^()]*)\)", r"((\2)**(1/(\1)))", s)
        s = re.sub(r"\\sqrt\(([^()]*)\)", r"sqrt(\1)", s)
    s = re.sub(r"\\sqrt\s*(\d+)", r"sqrt(\1)", s)
    s = re.sub(r"\\(log|ln)\s*(\d+(?:\.\d+)?|\\pi|\([^()]*\))", r"log(\2)", s)
    s = s.replace("\\pi", "pi").replace("^", "**")
    s = re.sub(r"(\d)\s*(pi|sqrt|log|\()", r"\1*\2", s)
    if "\\" in s or re.search(r"[a-zA-Z_]", re.sub(r"\b(pi|sqrt|log|E)\b", "", s)):
        return None
    try:
        v = sp.sympify(s, locals={"pi": sp.pi, "sqrt": sp.sqrt, "log": sp.log, "E": sp.E})
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(v, sp.Expr):
        return None
    return v if v.is_number and not v.free_symbols else None


def arithmetic_statements(tex: str) -> list:
    """Every `<closed form> = <decimal>` inside $...$ (also with \\approx or a trailing \\dots)."""
    out = []
    for m in re.finditer(r"\$\$(.+?)\$\$|\$([^$]+)\$", tex, re.S):
        body = m.group(1) if m.group(1) is not None else m.group(2)
        mm = re.match(r"^(.*?)(=|\\approx)\s*(\d+\.\d+)\s*(\\dots|\\ldots|\.\.\.)?\s*$", body.strip())
        if not mm:
            continue
        lhs, rel, dec = mm.group(1), mm.group(2), mm.group(3)
        if "=" in lhs or not lhs.strip():
            lhs = re.split(r"=|\\le|\\ge|<|>", lhs)[-1]
        val = latex_to_sympy(lhs)
        out.append({"text": "$" + body.strip() + "$", "lhs": lhs.strip(), "stated": dec, "relation": rel,
                    "value": None if val is None else str(sp.N(val, 30))})
    return out


def agrees(stated: str, value: str) -> tuple[bool, str]:
    d = len(stated.split(".")[1])
    q = Decimal(1).scaleb(-d)
    v = Decimal(value)
    rounded = v.quantize(q, rounding=ROUND_HALF_EVEN)
    rounded_up = v.quantize(q, rounding=ROUND_HALF_UP)
    trunc = v.quantize(q, rounding=ROUND_DOWN)
    st = Decimal(stated)
    ok = st in (rounded, rounded_up, trunc)
    return ok, f"exact value {v:.{d + 4}f}; rounded {rounded}, truncated {trunc}"
