"""Look for a call where a surviving mutant and the original give different answers."""

import json
import random
from pathlib import Path

from mutate import HERE, SOURCE, mutants

CALLS = 200_000
LENGTH = 25


def load(code: str):
    space = {"__name__": "floor_under_test"}
    exec(compile(code, SOURCE, "exec"), space)
    return space["Floor"]


def random_game(rng: random.Random):
    """Constructor arguments and a list of calls, with times that never go back."""
    setup = rng.choice([{}, {"max_talk": 1000}, {"max_talk": 1000, "queue_limit": 1}])
    limit, now, calls = setup.get("max_talk", 30_000), 0, []
    for _ in range(LENGTH):
        now += rng.choice([0, 1, limit // 4, limit // 2, limit - 1, limit])
        name, user = rng.choice(["request", "request", "release", "talker", "remaining"]), rng.choice("abcd")
        if name == "request":
            priority = rng.choice([None, 0, 1, 5])
            calls.append((name, (user, now) if priority is None else (user, now, priority)))
        elif name == "release":
            calls.append((name, (user, now)))
        else:
            calls.append((name, (now,)))
    return setup, calls


def first_difference(original, mutant, seed: int = 1):
    rng = random.Random(seed)
    for played in range(CALLS // LENGTH):
        setup, calls = random_game(rng)
        a, b = original(**setup), mutant(**setup)
        for i, (name, args) in enumerate(calls):
            want, got = getattr(a, name)(*args), getattr(b, name)(*args)
            if want != got:
                return played * LENGTH + i + 1, f"{name}{args}: {want!r} became {got!r}"
    return None


def main() -> None:
    results = json.loads(Path(HERE, "results.json").read_text())
    original = load((HERE / SOURCE).read_text())
    for m in mutants():
        if not results[m["id"]]:
            found = first_difference(original, load(m["code"]))
            print(m["id"], f"differs at call {found[0]}, {found[1]}" if found
                  else f"no difference in {CALLS:,} calls")


if __name__ == "__main__":
    main()
