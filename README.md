# Grounded or not

A small, deterministic claim checker for short policy text. It compares the
answer's extracted facts to the best matching reference sentence; it does not
use a model, embeddings, or external services.

## Run

Use file paths for both inputs:

```sh
python -m grounded examples/policy.txt examples/answer.txt
python -m grounded examples/policy.txt examples/answer.txt --json
```

The table and JSON include each claim, its verdict, a short reason, and the
evidence sentence. The table ends with a per-answer count summary.

## Test

```sh
pytest
```

The hand-written refund examples are in `examples.json`. Pytest also runs a
fixed mutation set and prints its detection scorecard in the terminal summary.
The first fixed run gave the paraphrase control 1.0 claim coverage and the
invented clause 0.25. `MIN_CLAIM_COVERAGE` is 0.8, between those observed
values, with margin above the invented-clause result. Each mutation has a
specific expected verdict in the tests. There were no remaining known misses
in this small set, so none are marked xfail.

## Limits

Regex extraction only recognizes the listed wording and common number units.
It can miss paraphrases outside the control set, confuse scope in complex
sentences, or treat an unrecognized factual difference as supported. The
scorecard measures this fixed stress set, not general accuracy.

The next change I would make is to add counterexamples for ambiguous conditions
and noun phrase scope, then check whether the same matching gate still holds.

## Plan notes

- Kept to Python's standard library plus pytest; no NLP dependency was added.
- Kept plain functions and one verdict dataclass; thresholds are named and explained.
