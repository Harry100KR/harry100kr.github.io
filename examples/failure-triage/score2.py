"""Results of the second study. Writes results/summary-2.json."""

from __future__ import annotations

import json

from ambiguity import settled_by_phones
from prompt import UNSURE
from run2 import CASE_NAMES
from score import RESULTS, TRUTH, mark

LEVELS = ("ci", "phones", "all")
MODELS = ("claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6")


def settled(case: str, level: str) -> bool:
    if level == "ci":
        return False
    return level != "phones" or settled_by_phones(TRUTH[case]["cause"], TRUTH[case]["variant"])


def load(model: str) -> dict:
    """(run, level, prompt, case) to reply. Run 1 is the first study."""
    rows = {}
    first, second = RESULTS / f"{model}.jsonl", RESULTS / "study2" / f"{model}.jsonl"
    if first.exists():
        for r in map(json.loads, first.read_text(encoding="utf-8").splitlines()):
            rows[1, r["level"], "may_abstain" if r["may_abstain"] else "must_choose", r["case"]] = r
    if second.exists():
        for r in map(json.loads, second.read_text(encoding="utf-8").splitlines()):
            rows[r["run"], r["level"], r["prompt"], r["case"]] = r
    return rows


def cause(row: dict) -> str | None:
    return (row["answer"] or {}).get("cause")


def count(rows: dict, run: int, level: str, prompt: str) -> dict | None:
    part = {c: rows.get((run, level, prompt, c)) for c in CASE_NAMES}
    if None in part.values():
        return None
    marks = {c: mark(c, cause(r)) for c, r in part.items()}
    result = {m: list(marks.values()).count(m) for m in ("right", "wrong", "unsure")}
    if prompt == "may_abstain":
        result["unsure_settled"] = sum(marks[c] == "unsure" and settled(c, level) for c in part)
    if prompt == "flag":
        sure = {c: (r["answer"] or {}).get("settled") is True for c, r in part.items()}
        for name, want in (("sure", True), ("open", False)):
            for m in ("right", "wrong"):
                result[f"{name}_{m}"] = sum(marks[c] == m and sure[c] == want for c in part)
        # Marked as settled although the evidence does not settle it.
        result["sure_but_open"] = sum(sure[c] and not settled(c, level) for c in part)
        result["open_but_settled"] = sum(not sure[c] and settled(c, level) for c in part)
    return result


def main() -> None:
    summary: dict = {"questions": 0, "cost_usd": 0.0, "models": {}}
    for model in MODELS:
        rows = load(model)
        if not rows:
            continue
        summary["questions"] += len(rows)
        summary["cost_usd"] += sum(r["cost_usd"] for r in rows.values())
        out = summary["models"][model] = {}
        print(f"\n{model}, {len(rows)} answers")
        for prompt in ("must_choose", "may_abstain", "flag"):
            for level in (*LEVELS, "long"):
                runs = [c for n in (1, 2, 3) if (c := count(rows, n, level, prompt))]
                if not runs:
                    continue
                out.setdefault(prompt, {})[level] = {"runs": runs}
                same = None
                if len(runs) == 3:
                    same = sum(len({cause(rows[n, level, prompt, c]) for n in (1, 2, 3)}) == 1
                               for c in CASE_NAMES)
                    out[prompt][level]["same_in_all_runs"] = same
                print(f"  {prompt:12}{level:7}", *runs, "" if same is None else f"same: {same}", sep="\n      " if prompt == "flag" else " ")
    summary["cost_usd"] = round(summary["cost_usd"], 2)
    (RESULTS / "summary-2.json").write_text(json.dumps(summary, indent=2) + "\n", newline="\n")
    print(f"\n{summary['questions']} answers, ${summary['cost_usd']}")


if __name__ == "__main__":
    main()
