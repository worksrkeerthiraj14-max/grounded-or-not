# Grounded or not

A deterministic claim checker for short policy text. It extracts claims from an
answer, matches each claim to a reference sentence, and returns a verdict with
a reason and the evidence it used.

## Test

```sh
pip install -r requirements-dev.txt && pytest
```

Tested on Python 3.8 and 3.12.

## CLI example

```sh
python -m grounded examples/policy.txt examples/answer.txt
```

```text
CLAIM | VERDICT | REASON | EVIDENCE
Customers may request a refund within 60 days of purchase. | contradicted | day value ['60'] differs from evidence. | Customers may request a refund within 30 days of purchase.
Digital items are refundable. | contradicted | Negation differs between the claim and its evidence. | Digital items are non-refundable.
Summary: supported=0, contradicted=2, not_in_reference=0; total=2
```

Add `--json` for machine-readable claim verdicts.

## Mutation scorecard

Pytest prints the results for this fixed set. Each row shows how many cases
matched the expected verdict, with expected failures counted as misses.

```text
dropped condition: 0/1 (0%)
duration paraphrase: 0/1 (0%)
invented clause: 1/1 (100%)
modal change: 1/1 (100%)
negation flip: 1/1 (100%)
non-refundable flip: 1/1 (100%)
number swap: 1/1 (100%)
quantifier change: 1/1 (100%)
subject swap: 1/1 (100%)
paraphrase control: 1/1 supported (100%)
```

One case per type: this is a smoke test of each failure mode, not a benchmark.

## Where it gets it wrong

- **Duration paraphrase.** It returns `not_in_reference` for “within two weeks”
  when the policy says “within 14 days.” Word matching misses the equivalence.
- **Dropped condition.** It returns `supported` for “Refunds are available”
  when the policy says refunds are available only if items are unused.

## Where I pushed back on the initial plan

- I chose claim coverage over symmetric overlap so an invented clause tacked onto a true sentence is caught instead of passing as supported.
- I made number comparisons unit-aware so values are compared within the same unit.

## One thing I'd change

I'd replace word matching with a small entailment model and run the same
scorecard to see whether it fixes the known misses while preserving the
verdicts the checker already gets right.
