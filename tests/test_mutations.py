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

HARDER_CASES = [
    pytest.param(
        "duration paraphrase",
        "Customers may request a refund within 14 days of purchase.",
        "Customers may request a refund within two weeks of purchase.",
        ("supported",),
        marks=pytest.mark.xfail(
            strict=True,
            reason="Word matching misses the equivalence between two weeks and 14 days.",
        ),
        id="duration-paraphrase",
    ),
    pytest.param(
        "non-refundable flip",
        "Digital items are non-refundable.",
        "Digital items are refundable.",
        ("contradicted",),
        id="non-refundable-flip",
    ),
    pytest.param(
        "dropped condition",
        "Refunds are available only if items are unused.",
        "Refunds are available.",
        ("contradicted", "not_in_reference"),
        marks=pytest.mark.xfail(
            strict=True,
            reason="The checker accepts the claim after it drops the unused-items condition.",
        ),
        id="dropped-condition",
    ),
    pytest.param(
        "subject swap",
        "Gift cards are not refundable.",
        "Store credit is not refundable.",
        ("not_in_reference",),
        id="subject-swap",
    ),
]

@pytest.mark.parametrize(
    "kind,reference,claim,expected",
    [(kind, reference, claim, (expected,)) for kind, reference, claim, expected in CASES]
    + HARDER_CASES,
)
def test_mutations(kind, reference, claim, expected, request):
    verdicts = check_answer(reference, claim)
    verdict = verdicts[-1].verdict if kind == "invented clause" else verdicts[0].verdict
    scores = getattr(request.config, "_mutation_scores", {})
    scores.setdefault(kind, []).append(verdict in expected)
    request.config._mutation_scores = scores
    assert verdict in expected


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
