import sys
from pathlib import Path

# Some older pytest launchers omit the project root from sys.path.
sys.path.insert(0, str(Path(__file__).parents[1]))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    scores = getattr(config, "_mutation_scores", {})
    paraphrases = getattr(config, "_paraphrase_scores", [])
    if not scores and not paraphrases:
        return
    terminalreporter.write_sep("=", "Grounded checker mutation scorecard")
    for kind, outcomes in sorted(scores.items()):
        rate = sum(outcomes) / len(outcomes)
        terminalreporter.write_line(f"{kind}: {sum(outcomes)}/{len(outcomes)} ({rate:.0%})")
    if paraphrases:
        rate = sum(paraphrases) / len(paraphrases)
        terminalreporter.write_line(f"paraphrase control: {sum(paraphrases)}/{len(paraphrases)} supported ({rate:.0%})")
