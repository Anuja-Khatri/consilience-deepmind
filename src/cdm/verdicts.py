"""The closed verdict sets (see docs/SPEC.md §2)."""
from __future__ import annotations

CLAIM_VERDICTS = ("matches", "mismatch", "not_comparable", "not_checkable")
CHECK_VERDICTS = ("pass", "exception", "unparseable")


def claim(cid: str, source: str, quote: str, claim_text: str, verdict: str, detail: str,
          evidence: dict | None = None, condition: str | None = None) -> dict:
    if verdict not in CLAIM_VERDICTS:
        raise ValueError(f"unknown claim verdict {verdict!r}")
    if verdict in ("not_comparable", "not_checkable") and not condition:
        raise ValueError(f"{cid}: {verdict} needs a named condition or reason")
    out = {"id": cid, "source": source, "quote": quote, "claim": claim_text, "verdict": verdict,
           "detail": detail, "evidence": evidence or {}}
    if condition:
        out["condition"] = condition
    return out


def check(cid: str, title: str, n_checked: int, exceptions: list, unparseable: list | None = None,
          note: str = "", max_listed: int = 200) -> dict:
    """A row/file check. Exceptions are dicts with at least an 'id'. All are counted; up to
    max_listed are listed in the JSON (the full list goes to a CSV when longer)."""
    unparseable = unparseable or []
    exceptions = sorted(exceptions, key=lambda e: str(e.get("id")))
    unparseable = sorted(unparseable, key=lambda e: str(e.get("id")))
    verdict = "pass" if not exceptions and not unparseable else ("exception" if exceptions else "unparseable")
    return {"id": cid, "title": title, "verdict": verdict, "n_checked": int(n_checked),
            "n_exceptions": len(exceptions), "n_unparseable": len(unparseable),
            "exceptions": exceptions[:max_listed], "unparseable": unparseable[:max_listed],
            "exceptions_truncated": len(exceptions) > max_listed, "note": note}
