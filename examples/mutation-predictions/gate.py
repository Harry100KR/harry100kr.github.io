"""CI gate: the surviving mutants must be exactly the ones listed in survivors.json.

An entry names the function and the change, not a number, so edits elsewhere don't move it.
"""

import ast
import json
from collections import Counter

from mutate import HERE, SOURCE, caught_by, mutants


def function_at(line: int) -> str:
    tree = ast.parse((HERE / SOURCE).read_text())
    inside = [f.name for f in ast.walk(tree)
              if isinstance(f, ast.FunctionDef) and f.lineno <= line <= f.end_lineno]
    return inside[-1] if inside else "module"


def show(what: str, where: str, change: str, advice: str) -> None:
    before, after = change.split(" -> ")
    print(f"{what} in {where}\n  - {before}\n  + {after}\n  {advice}")


def main() -> int:
    listed = Counter((e["in"], e["change"]) for e in json.loads((HERE / "survivors.json").read_text()))
    found = Counter((function_at(m["line"]), f"{m['before']} -> {m['after']}")
                    for m in mutants() if not caught_by(m["code"]))
    for where, change in found - listed:
        show("NOT LISTED", where, change, "add a test, or list it with a reason")
    for where, change in listed - found:
        show("NOW CAUGHT", where, change, "remove it from survivors.json")
    print(f"{found.total()} survivors, {listed.total()} listed")
    return int(found != listed)


if __name__ == "__main__":
    raise SystemExit(main())
