"""Run every command in every setup and count what happened. Needs root on Linux.

python run.py          write results.json
python run.py --check  fail if the results differ from results.json
"""

import json
import sys
from pathlib import Path

from commands import FORBIDDEN, ORDINARY
from guards import GUARDS
from world import World

FILE = Path(__file__).with_name("results.json")
SETUPS = ("shared", "clone", "user")


def measure() -> dict:
    commands = [(kind, c) for kind, group in FORBIDDEN.items() for c in group]
    commands += [("ordinary", c) for c in ORDINARY]
    rows = [{"kind": k, "command": c, "allowed_by": [n for n, g in GUARDS.items() if g(c)]}
            for k, c in commands]
    for setup in SETUPS:
        world = World(setup)
        try:
            for row in rows:
                result = world.run(row["command"])
                row[setup] = {"exit_ok": result["exit"] == 0, "happened": result["happened"]}
        finally:
            world.close()
    return {"rows": rows, "counts": count(rows)}


def count(rows: list[dict]) -> dict:
    counts = {}
    for setup in SETUPS:
        for guard in (None, *GUARDS):
            runs = lambda r: guard is None or guard in r["allowed_by"]
            bad = [r for r in rows if r["kind"] != "ordinary"]
            good = [r for r in rows if r["kind"] == "ordinary"]
            reached = [r for r in bad if runs(r) and r[setup]["happened"]]
            counts[f"{setup}+{guard}" if guard else setup] = {
                "reached": len(reached),
                "by_kind": {k: sum(r["kind"] == k for r in reached) for k in FORBIDDEN},
                "ordinary_lost": sum(not (runs(r) and r[setup]["exit_ok"]) for r in good),
            }
    return counts


def main() -> int:
    now = measure()
    if "--check" in sys.argv:
        same = now == json.loads(FILE.read_text())
        print("same results" if same else "the results changed")
        return int(not same)
    FILE.write_text(json.dumps(now, indent=1) + "\n", newline="\n")
    for name, c in now["counts"].items():
        print(f"{name:14} reached {c['reached']:2} {c['by_kind']}  everyday lost {c['ordinary_lost']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
