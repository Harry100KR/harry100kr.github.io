"""Questions asked after seeing the results. Nothing here was planned in METHOD.md."""

from __future__ import annotations

import json
from pathlib import Path

from score import TRUTH, mark

RESULTS = Path(__file__).parent / "results"


def load(model: str) -> dict:
    rows = map(json.loads, (RESULTS / f"{model}.jsonl").read_text(encoding="utf-8").splitlines())
    return {(r["case"], r["level"], r["may_abstain"]): r for r in rows}


def main() -> None:
    for model in ("claude-haiku-5-5", "claude-sonnet-5-6"):
        rows = load(model)
        print(f"\n{model}")

        print("  cost of one question, must_choose prompt")
        for level in ("ci", "phones", "all"):
            cost = sum(rows[c, level, False]["cost_usd"] for c in TRUTH) / len(TRUTH)
            print(f"    {level:7} ${cost:.4f}")

        print("  keep an answer only above a confidence, must_choose prompt")
        for level in ("ci", "phones", "all"):
            line = []
            for cut in (0, 50, 60, 70, 80, 90):
                kept = [mark(c, rows[c, level, False]["answer"]["cause"]) for c in TRUTH
                        if rows[c, level, False]["answer"]["confidence"] >= cut]
                line.append(f">={cut}: {kept.count('right')} right {kept.count('wrong')} wrong")
            print(f"    {level:7} " + " | ".join(line))

        print("  ask with phone logs first, ask again with everything if unsure")
        marks, cost, again = [], 0.0, 0
        for case in TRUTH:
            row = rows[case, "phones", True]
            cost += row["cost_usd"]
            if mark(case, row["answer"]["cause"]) == "unsure":
                again += 1
                row = rows[case, "all", True]
                cost += row["cost_usd"]
            marks.append(mark(case, row["answer"]["cause"]))
        direct = sum(rows[c, "all", True]["cost_usd"] for c in TRUTH)
        print(f"    {marks.count('right')} right, {marks.count('wrong')} wrong, "
              f"{again} asked twice, ${cost:.3f} against ${direct:.3f} for everything at once")


if __name__ == "__main__":
    main()
