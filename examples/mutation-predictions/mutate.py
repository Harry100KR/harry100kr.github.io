"""Make one small change at a time to floor.py and see whether the tests notice.

python mutate.py list    show every mutant
python mutate.py run     run the tests against each one, write results.json
python mutate.py --check fail if the results differ from results.json
"""

from __future__ import annotations

import ast
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
SOURCE = "floor.py"
TIMEOUT = 5  # seconds

COMPARE = {
    ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
}
FLIP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.And: ast.Or, ast.Or: ast.And}


def changes(node: ast.AST):
    """Yield (what, edit) for every change this node allows."""
    if isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            if type(op) in COMPARE:
                yield "comparison", lambda n, i=i, t=COMPARE[type(op)]: n.ops.__setitem__(i, t())
    if isinstance(node, (ast.BinOp, ast.BoolOp)) and type(node.op) in FLIP:
        yield "operator", lambda n, t=FLIP[type(node.op)]: setattr(n, "op", t())
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        yield "sign", lambda n: setattr(n, "op", ast.UAdd())
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            yield "constant", lambda n: setattr(n, "value", not n.value)
        elif isinstance(node.value, int):
            yield "constant", lambda n: setattr(n, "value", n.value + 1)


def droppable(stmt: ast.stmt) -> bool:
    """Calls on their own line and assignments can be removed. Docstrings can't."""
    call = isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
    return call or isinstance(stmt, ast.Assign)


def mutants() -> list[dict]:
    source = (HERE / SOURCE).read_text()
    tree = ast.parse(source)
    lines = ast.unparse(tree).splitlines()
    found = []

    def add(kind: str, line: int, mutated: ast.AST) -> None:
        code = ast.unparse(mutated)
        after = code.splitlines()
        i = next(i for i, (a, b) in enumerate(zip(lines, after)) if a != b)
        found.append({"kind": kind, "line": line, "before": lines[i].strip(),
                      "after": after[i].strip(), "code": code})

    for index, node in enumerate(ast.walk(tree)):
        for nth, (kind, _) in enumerate(changes(node)):
            mutated = copy.deepcopy(tree)
            target = list(ast.walk(mutated))[index]
            list(changes(target))[nth][1](target)
            add(kind, node.lineno, mutated)
        if isinstance(node, (ast.FunctionDef, ast.If, ast.While)):
            for field in ("body", "orelse"):
                for i, stmt in enumerate(getattr(node, field, None) or []):
                    if droppable(stmt):
                        mutated = copy.deepcopy(tree)
                        target = list(ast.walk(mutated))[index]
                        getattr(target, field)[i] = ast.Pass()
                        add("removed line", stmt.lineno, mutated)
    found.sort(key=lambda m: m["line"])  # stable, so the numbering never changes
    for number, mutant in enumerate(found, 1):
        mutant["id"] = f"M{number:02}"
    return found


RUNNER = """
import sys, unittest
for name in sys.argv[1:]:
    print("start", name, flush=True)
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(name).run(result)
    print("ok" if result.wasSuccessful() else "fail", name, flush=True)
"""


def test_names(module: str) -> list[str]:
    """Every test in a module, in file order."""
    tree = ast.parse((HERE / f"{module}.py").read_text())
    return [f"{module}.{c.name}.{f.name}" for c in tree.body if isinstance(c, ast.ClassDef)
            for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test")]


def caught_by(code: str, module: str = "test_floor") -> list[str]:
    """Names of the tests that fail on this code. A test that hangs has failed."""
    left, failed = test_names(module), []
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, SOURCE).write_text(code)
        Path(folder, f"{module}.py").write_text((HERE / f"{module}.py").read_text())
        while left:
            process = subprocess.Popen([sys.executable, "-B", "-c", RUNNER, *left], cwd=folder,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            try:
                out, _ = process.communicate(timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                process.kill()
                out, _ = process.communicate()
            seen = [line.split() for line in out.splitlines()]
            finished = [name for word, name in seen if word != "start"]
            failed += [name for word, name in seen if word == "fail"]
            started = [name for word, name in seen if word == "start"]
            failed += [name for name in started if name not in finished]
            if not started:
                return left  # the module does not even import
            left = [name for name in left if name not in started]
    return [name.rsplit(".", 1)[1] for name in failed]


def main() -> int:
    everything = mutants()
    if "list" in sys.argv:
        for m in everything:
            print(f"{m['id']} line {m['line']:2} {m['kind']:12} {m['before']}  ->  {m['after']}")
        return 0
    if caught_by(ast.unparse(ast.parse((HERE / SOURCE).read_text()))):
        raise SystemExit("the tests fail on the unchanged code")
    now = {m["id"]: caught_by(m["code"]) for m in everything}
    file = HERE / "results.json"
    if "--check" in sys.argv:
        stored = json.loads(file.read_text())
        changed = [i for i in now if now[i] != stored.get(i)]
        print(f"{len(now)} mutants, {len(changed)} results changed", *changed)
        return bool(changed)
    file.write_text(json.dumps(now, indent=1) + "\n", newline="\n")
    print(f"{sum(map(bool, now.values()))} of {len(now)} caught")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
