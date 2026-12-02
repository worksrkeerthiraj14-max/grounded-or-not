from __future__ import annotations

import argparse
import json
from pathlib import Path

from .checker import check_answer


def main() -> int:
    parser = argparse.ArgumentParser(description="Check each answer claim against a reference file.")
    parser.add_argument("reference", help="Path to the reference text file")
    parser.add_argument("answer", help="Path to the answer text file")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args()
    verdicts = check_answer(Path(args.reference).read_text(), Path(args.answer).read_text())
    counts = {name: sum(v.verdict == name for v in verdicts) for name in ("supported", "contradicted", "not_in_reference")}
    if args.json:
        print(json.dumps([v.as_dict() for v in verdicts], indent=2))
    else:
        print("CLAIM | VERDICT | REASON | EVIDENCE")
        for v in verdicts:
            print(f"{v.claim} | {v.verdict} | {v.reason} | {v.evidence}")
        print("Summary: " + ", ".join(f"{k}={n}" for k, n in counts.items()) + f"; total={len(verdicts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
