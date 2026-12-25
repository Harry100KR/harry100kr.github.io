"""Count right, wrong and unsure answers. Writes results/summary.json."""

from __future__ import annotations

import json
from math import sqrt
from pathlib import Path

import rules
from prompt import CASES, LEVELS, UNSURE, build, files

RESULTS = Path(__file__).parent / "results"
TRUTH = json.loads((CASES / "truth.json").read_text(encoding="utf-8"))


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    p, d = k / n, 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, mid - half), 3), round(min(1, mid + half), 3)]


def mark(case: str, cause: str | None) -> str:
    return "right" if cause == TRUTH[case]["cause"] else "unsure" if cause == UNSURE else "wrong"


def solvable(case: str, level: str) -> bool:
    """METHOD.md, "What can be known"."""
    truth = TRUTH[case]
    from_phones = truth["cause"] != "server" and (truth["cause"], truth["variant"]) != ("network", 0)
    return level == "all" or (level == "phones" and from_phones)


def summarise(rows: list[dict]) -> dict:
    for r in rows:
        r["mark"] = mark(r["case"], (r["answer"] or {}).get("cause"))
    pick = lambda m: [r for r in rows if r["mark"] == m]
    sure = lambda m: [r["answer"]["confidence"] for r in pick(m)
                      if r["answer"] and isinstance(r["answer"].get("confidence"), (int, float))]
    mean = lambda v: round(sum(v) / len(v), 1) if v else None
    quotes = missing = 0
    for r in rows:
        # "Copied exactly from above" allows any line of the prompt.
        text = build(r["case"], r["level"], r["may_abstain"])
        for line in (r["answer"] or {}).get("evidence") or []:
            quotes += 1
            missing += str(line).strip() not in text
    n = len(rows)
    return {
        "n": n, **{m: len(pick(m)) for m in ("right", "wrong", "unsure")},
        "wrong_interval": wilson(len(pick("wrong")), n),
        "unsure_but_solvable": sum(solvable(r["case"], r["level"]) for r in pick("unsure")),
        "right_but_a_guess": sum(not solvable(r["case"], r["level"]) for r in pick("right")),
        "unreadable": sum(r["answer"] is None for r in rows),
        "confidence_right": mean(sure("right")), "confidence_wrong": mean(sure("wrong")),
        "quotes": quotes, "quotes_not_in_prompt": missing,
        "input_tokens": sum(r["input_tokens"] for r in rows),
        "output_tokens": sum(r["output_tokens"] for r in rows),
        "cost_usd": round(sum(r["cost_usd"] for r in rows), 4),
        "median_ms": sorted(r["ms"] for r in rows)[n // 2],
        "wrong_cases": {r["case"]: [TRUTH[r["case"]]["cause"], (r["answer"] or {}).get("cause")]
                        for r in pick("wrong")},
    }


def main() -> None:
    summary = {"rules": {}}
    for level in LEVELS:
        marks = [mark(c, rules.triage(files(c, level))) for c in TRUTH]
        summary["rules"][level] = {m: marks.count(m) for m in ("right", "wrong", "unsure")}
    print(f"{'':28}{'level':8}{'right':>6}{'wrong':>6}{'unsure':>7}")
    for level, r in summary["rules"].items():
        print(f"{'rules':28}{level:8}{r['right']:6}{r['wrong']:6}{r['unsure']:7}")
    for path in sorted(RESULTS.glob("*.jsonl")):
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
        for may_abstain in (False, True):
            arm = "may_abstain" if may_abstain else "must_choose"
            for level in LEVELS:
                part = [r for r in rows if r["level"] == level and r["may_abstain"] == may_abstain]
                if not part:
                    continue
                s = summarise(part)
                summary.setdefault(path.stem, {}).setdefault(arm, {})[level] = s
                print(f"{path.stem[:16] + ' ' + arm:28}{level:8}{s['right']:6}{s['wrong']:6}{s['unsure']:7}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", newline="\n")


if __name__ == "__main__":
    main()
