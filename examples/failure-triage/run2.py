"""Second study. Finished answers are kept, so a run can resume.

    python run2.py claude-haiku-5-5 repeat flag long
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import prompt
import prompt2
from run import RESULTS, ask, parse

CASE_NAMES = sorted(p.name for p in prompt.CASES.iterdir() if p.is_dir())
ARMS = {"must_choose": False, "may_abstain": True}
LEVELS = list(prompt.LEVELS)

PLANS = {
    # Run 1 of these questions is the first study.
    "repeat": [(n, l, a, c) for n in (2, 3) for a in ARMS for l in LEVELS for c in CASE_NAMES],
    "flag": [(n, l, "flag", c) for n in (1, 2) for l in LEVELS for c in CASE_NAMES],
    "long": [(1, "long", a, c) for a in ARMS for c in CASE_NAMES],
    "first": [(1, l, a, c) for a in ARMS for l in LEVELS for c in CASE_NAMES],
}


def text(level: str, arm: str, case: str) -> str:
    if arm == "flag":
        return prompt2.flag(case, level)
    if level == "long":
        return prompt2.long(case, ARMS[arm])
    return prompt.build(case, level, ARMS[arm])


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("model")
    args.add_argument("plans", nargs="+", choices=PLANS)
    args.add_argument("--jobs", type=int, default=5)
    args.add_argument("--limit", type=int)
    args = args.parse_args()
    folder = RESULTS / "study2"
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{args.model}.jsonl"
    old = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    done = {(r["run"], r["level"], r["prompt"], r["case"]) for r in old}
    todo = [q for p in args.plans for q in PLANS[p] if q not in done][: args.limit]

    def one(question):
        n, level, arm, case = question
        words = text(level, arm, case)
        for attempt in range(3):
            try:
                reply = ask(args.model, words)
                break
            except Exception as error:  # a failed call is repeated, an answer never is
                if attempt == 2 or "limit" in str(error).lower():
                    return error
                time.sleep(5)
        return {
            "run": n, "level": level, "prompt": arm, "case": case,
            "answer": parse(reply["result"]), "raw": reply["result"],
            "models": sorted(reply["modelUsage"]),
            "input_tokens": sum(reply["usage"].get(k, 0) for k in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "output_tokens": reply["usage"]["output_tokens"],
            "cost_usd": reply["total_cost_usd"], "ms": reply["duration_ms"],
            "prompt_sha256": hashlib.sha256(words.encode()).hexdigest(),
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    failed = 0
    with ThreadPoolExecutor(args.jobs) as pool, out.open("a", encoding="utf-8", newline="\n") as f:
        for row in pool.map(one, todo):
            if isinstance(row, Exception):
                failed += 1
                print("failed:", str(row)[:200])
                continue
            f.write(json.dumps(row) + "\n")
            f.flush()
    print(f"{args.model}: {len(todo) - failed} new answers, {failed} failed")


if __name__ == "__main__":
    main()
