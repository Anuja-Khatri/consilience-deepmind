import json

from cdm.imobench import run as I
from cdm.receipts import canonical_json, sha256_text


def _res(tmp):
    I.run()
    return json.loads((tmp / "results" / "imobench" / "results.json").read_text())


def test_broken_row_is_found_and_is_a_regression(fixture_env):
    r = _res(fixture_env)
    c = {x["id"]: x for x in r["checks"]}
    assert c["B1-1:answerbench_v2"]["verdict"] == "exception"
    assert [e["id"] for e in c["B1-1:answerbench_v2"]["exceptions"]] == ["imo-bench-algebra-002"]
    assert c["B1-1:answerbench_v1"]["verdict"] == "pass"
    assert [e["id"] for e in c["B5-4"]["exceptions"]] == ["imo-bench-algebra-002"]


def test_gradingbench_version_and_mapping(fixture_env):
    r = _res(fixture_env)
    c = {x["id"]: x for x in r["checks"]}
    assert c["B4-1"]["verdict"] == "pass"
    assert c["B3-2"]["verdict"] == "pass"
    cl = {x["id"]: x for x in r["claims"]}
    assert cl["B-C8"]["verdict"] == "not_comparable"
    assert cl["B-C8"]["evidence"]["equal_v1"] == 3 and cl["B-C8"]["evidence"]["equal_v2"] == 2


def test_counts_against_readme_are_mismatches_on_tiny_fixture(fixture_env):
    r = _res(fixture_env)
    cl = {x["id"]: x for x in r["claims"]}
    assert cl["B-C1"]["verdict"] == "mismatch"  # 3 rows, README says 400


def test_deterministic(fixture_env):
    a = _res(fixture_env)
    b = _res(fixture_env)
    assert sha256_text(canonical_json(a)) == sha256_text(canonical_json(b))
