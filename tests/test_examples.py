import json
from pathlib import Path

from grounded import check_answer


DATA = json.loads(Path(__file__).parents[1].joinpath("examples.json").read_text())


def test_handwritten_cases_have_expected_claim_verdicts():
    for case in DATA["cases"]:
        actual = [v.verdict for v in check_answer(DATA["reference"], case["answer"])]
        assert actual == case["expected"], case["name"]


def test_only_is_counted_once():
    reference = "Refunds are available only if requested within 30 days."
    result = check_answer(reference, "Refunds are available only if requested within 30 days.")
    assert [v.verdict for v in result] == ["supported"]


def test_numeric_value_with_a_different_unit_is_not_a_contradiction():
    result = check_answer("Refunds are available within 30 days.", "Refunds are available for $30.")
    assert result[0].verdict == "not_in_reference"
