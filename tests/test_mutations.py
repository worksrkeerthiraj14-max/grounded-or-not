import pytest

from grounded import check_answer


CASES = [
    ("number swap", "Refunds are available within 30 days of purchase.", "Refunds are available within 60 days of purchase.", "contradicted"),
    ("negation flip", "Digital items are refundable.", "Digital items are not refundable.", "contradicted"),
    ("modal change", "Customers must include an order number.", "Customers may include an order number.", "contradicted"),
    ("quantifier change", "All refunds require a receipt.", "Some refunds require a receipt.", "contradicted"),
    ("invented clause", "Customers may request a refund within 30 days.", "Customers may request a refund within 30 days and customers receive a free gift.", "not_in_reference"),
]
PARAPHRASES = [
    ("Customers can request refunds within 30 days of purchase.", "Within 30 days of purchase, customers may request refunds."),
]


@pytest.mark.parametrize("kind,reference,claim,expected", CASES)
def test_mutations(kind, reference, claim, expected, request):
    verdicts = check_answer(reference, claim)
    verdict = verdicts[-1].verdict if kind == "invented clause" else verdicts[0].verdict
    scores = getattr(request.config, "_mutation_scores", {})
    scores.setdefault(kind, []).append(verdict == expected)
    request.config._mutation_scores = scores
    assert verdict == expected


def test_mutation_minimum_rates():
    # Exact per-case expectations above are the minimum rate: each fixed
    # mutation must be caught; the paraphrase control must remain supported.
    assert all((check_answer(reference, claim)[-1].verdict if kind == "invented clause"
                else check_answer(reference, claim)[0].verdict) == expected
               for kind, reference, claim, expected in CASES)
    assert all(check_answer(reference, claim)[0].verdict == "supported"
               for reference, claim in PARAPHRASES)


@pytest.mark.parametrize("reference,claim", PARAPHRASES)
def test_paraphrase_control(reference, claim, request):
    verdict = check_answer(reference, claim)[0].verdict
    scores = getattr(request.config, "_paraphrase_scores", [])
    scores.append(verdict == "supported")
    request.config._paraphrase_scores = scores
    assert verdict == "supported"
