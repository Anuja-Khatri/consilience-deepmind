"""Unit tests for the Formal Conjectures parser on a small synthetic Lean file."""
from pathlib import Path

from cdm.formalconj.run import parse_file

LEAN = '''
namespace Erdos9999

/-- Is it true? The answer is yes [Ab26]. -/
@[category research solved, question, AMS 11 5, formal_proof using lean4 at
  "https://github.com/a/b/blob/0123456789abcdef0123456789abcdef01234567/X.lean#L1"]
theorem erdos_9999 : True := by
  sorry

@[simp]
lemma helper : 1 = 1 := rfl

set_option linter.style.formal_proof_palomar false in
/-- A variant, with a comment after the attribute block. -/
@[category research open, AMS 11] -- a trailing comment
theorem erdos_9999.variants.weak : True := by
  sorry

@[category test, AMS 11, formal_proof using formal_conjectures at "https://example.com/x"]
theorem sanity : True := trivial

end Erdos9999
'''


def test_parse(tmp_path: Path):
    p = tmp_path / "FormalConjectures" / "ErdosProblems" / "9999.lean"
    p.parent.mkdir(parents=True)
    p.write_text(LEAN, encoding="utf-8")
    ds = parse_file(p, tmp_path)
    names = [d["name"] for d in ds]
    assert names == ["erdos_9999", "erdos_9999.variants.weak", "sanity"]  # @[simp] is skipped
    main = ds[0]
    assert main["categories"] == ["research solved"]
    assert main["question"] == "question"
    assert main["ams"] == [5, 11]
    assert main["formal_proofs"][0]["kind"] == "lean4"
    assert "answer is yes" in main["docstring"]
    assert not main["palomar_optout"]
    assert ds[1]["palomar_optout"]  # the opt-out sits between the previous declaration and this block
    assert ds[1]["categories"] == ["research open"]
    assert ds[2]["formal_proofs"][0]["url"] == "https://example.com/x"
