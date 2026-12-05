"""Score the classifier on hand-written sentences that share no template with training."""
from pathlib import Path

from .model import RiskModel


def evaluate(path="tests/hard_cases.tsv"):
    rows = [line.split("\t") for line in Path(path).read_text().splitlines() if line]
    scored = RiskModel().score([t for _, t in rows])
    risky = [s[2] != "safe" for s, (y, _) in zip(scored, rows) if y != "safe"]
    safe = [s[2] != "safe" for s, (y, _) in zip(scored, rows) if y == "safe"]
    for (y, t), s in zip(rows, scored):
        print(f"{y:11}{s[2]:10}{s[1]:.2f}  {t}")
    auto = [s[2] == "violation" for s, (y, _) in zip(scored, rows) if y == "safe"]
    print(f"safe auto-failed: {sum(auto)}/{len(auto)}")
    print(f"risky flagged: {sum(risky)}/{len(risky)}   safe wrongly flagged: {sum(safe)}/{len(safe)}")


if __name__ == "__main__":
    evaluate()
