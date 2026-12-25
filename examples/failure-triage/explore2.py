"""Numbers in the post that METHOD-2.md did not plan. All were added after the results."""

from __future__ import annotations

from collections import Counter

from prompt import UNSURE
from score import TRUTH, mark, wilson
from score2 import CASE_NAMES, LEVELS, MODELS, cause, load, settled

ROWS = {m: load(m) for m in MODELS}
HAIKU, SONNET, OPUS = MODELS


def verdict(row: dict, case: str) -> str:
    return mark(case, cause(row))


def costs() -> None:
    print("\nCost per question, first run, must_choose (USD)")
    for m, rows in ROWS.items():
        print(f"  {m:18}", *(f"{l} {sum(rows[1, l, 'must_choose', c]['cost_usd'] for c in CASE_NAMES) / 28:.4f}"
                             for l in LEVELS))
    rows = ROWS[SONNET]
    first = {c: rows[1, "phones", "may_abstain", c] for c in CASE_NAMES}
    again = [c for c in CASE_NAMES if cause(first[c]) == UNSURE]
    everything = lambda cases: sum(rows[1, "all", "may_abstain", c]["cost_usd"] for c in cases)
    steps = sum(r["cost_usd"] for r in first.values()) + everything(again)
    print(f"  Sonnet in two steps ({len(again)} asked again): {steps / everything(CASE_NAMES) - 1:+.0%}")


def confidence() -> None:
    print("\nConfidence, must_choose, all runs")
    for m, rows in ROWS.items():
        for level in LEVELS:
            part = [(verdict(r, c), r["answer"]["confidence"]) for (n, l, p, c), r in rows.items()
                    if l == level and p == "must_choose"]
            wrong, right = ([x for k, x in part if k == want] for want in ("wrong", "right"))
            mean = lambda xs: round(sum(xs) / len(xs)) if xs else "-"
            print(f"  {m:18}{level:7} max {max(x for _, x in part)}, mean when right {mean(right)},"
                  f" when wrong {mean(wrong)}", sorted(wrong) if level == "all" else "")


def misses() -> None:
    print("\nWrong causes with every log, all runs and prompts")
    for m, rows in ROWS.items():
        print(f"  {m:18}", dict(Counter(
            f"{TRUTH[c]['cause']} called {cause(r)}" for (n, l, p, c), r in rows.items()
            if l in ("all", "long") and verdict(r, c) == "wrong")))


def shared() -> None:
    print("\nSame wrong cause from all three models, must_choose, first run")
    for level in LEVELS:
        same = [c for c in CASE_NAMES
                if len({cause(ROWS[m][1, level, "must_choose", c]) for m in MODELS}) == 1
                and verdict(ROWS[HAIKU][1, level, "must_choose", c], c) == "wrong"]
        some = [c for c in CASE_NAMES
                if any(verdict(ROWS[m][1, level, "must_choose", c], c) == "wrong" for m in MODELS)]
        print(f"  {level:7} {len(same)} of {len(some)} cases that any model got wrong", same)


def abstained() -> None:
    print("\nPhone logs: answers that were right when forced and declined when allowed, first run")
    for m, rows in ROWS.items():
        lost = [c for c in CASE_NAMES if verdict(rows[1, "phones", "must_choose", c], c) == "right"
                and cause(rows[1, "phones", "may_abstain", c]) == UNSURE]
        print(f"  {m:18} {len(lost)}, of which the logs settle {sum(settled(c, 'phones') for c in lost)}")


def flags() -> None:
    print("\nPrompt flag, both runs")
    every = set()
    leads = {l: Counter() for l in LEVELS}
    for m in (HAIKU, SONNET):
        rows = [(l, c, r) for (n, l, p, c), r in ROWS[m].items() if p == "flag"]
        sure = [(l, c, r) for l, c, r in rows if r["answer"]["settled"] is True]
        every |= {c for _, c, _ in sure}
        for l, c, r in rows:
            if r["answer"]["settled"] is not True:
                leads[l][verdict(r, c)] += 1
        could = [(l, c, r) for l, c, r in rows if settled(c, l)]
        opened = [r for l, c, r in rows if l == "phones" and not settled(c, l)]
        named = [r for r in opened if any(w in r["answer"].get("missing", "").lower()
                                          for w in ("server", "capture"))]
        print(f"  {m:18} marked settled {len(sure)} {dict(Counter(l for l, *_ in sure))},"
              f" wrong {sum(verdict(r, c) == 'wrong' for _, c, r in sure)};"
              f" could be settled {len(could)}, could not {len(rows) - len(could)};"
              f" names the server log or capture {len(named)} of {len(opened)}")
        for level in ("phones", "all"):
            kept = [sum(l == level and verdict(r, c) == "right" for l, c, r in sure)]
            print(f"    {level}: {kept[0]} settled and right over two runs")
    print("  open answers that named the right cause:",
          *(f"{l} {n['right']} of {n.total()}" for l, n in leads.items()))
    print(f"  different cases marked settled: {len(every)};"
          f" 0 wrong of {len(every)} fits up to {wilson(0, len(every))[1]:.0%}")


if __name__ == "__main__":
    for part in (costs, confidence, misses, shared, abstained, flags):
        part()
