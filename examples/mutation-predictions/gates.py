"""Weaken the test suite one test at a time and ask four CI gates whether they notice.

Needs coverage.py for the first gate: pip install coverage==7.18.1
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from mutate import HERE, SOURCE, caught_by, mutants, test_names

THRESHOLD = 75


def branch_coverage(names: list[str]) -> float:
    """Branch coverage of floor.py when only these tests run."""
    with tempfile.TemporaryDirectory() as data:
        base = [sys.executable, "-B", "-m", "coverage"]
        file = f"--data-file={data}/cov"
        subprocess.run([*base, "run", file, "--branch", f"--include=*/{SOURCE}", "-m", "unittest", "-q",
                        *names], cwd=HERE, check=True, capture_output=True)
        subprocess.run([*base, "json", file, "-q", "-o", f"{data}/cov.json"], cwd=HERE, check=True)
        return json.loads(Path(data, "cov.json").read_text())["totals"]["percent_covered"]


def main() -> None:
    old = json.loads((HERE / "results.json").read_text())
    new = {m["id"]: caught_by(m["code"], "test_gaps") for m in mutants()}
    names = test_names("test_floor")
    short = lambda n: n.rsplit(".", 1)[1]
    before = {i for i, tests in old.items() if not tests}
    score = lambda survivors: 100 * (len(old) - len(survivors)) / len(old)
    report = {"score": round(score(before), 1), "removed": {}, "pairs": {}}

    after = {}
    for name in names:
        gone = {i for i, tests in old.items() if not set(tests) - {short(name)}}
        after[short(name)] = gone
        cover = branch_coverage([n for n in names if n != name])
        report["removed"][short(name)] = {
            "newly_missed": sorted(gone - before), "score": round(score(gone), 1),
            "coverage": round(cover, 1),
            "noticed_by": [gate for gate, hit in {
                "coverage": cover < 100, "threshold": score(gone) < THRESHOLD,
                "ratchet": score(gone) < score(before), "list": gone != before}.items() if hit]}

    for gap in test_names("test_gaps"):
        fixed = {i for i, tests in new.items() if short(gap) in tests}
        report["pairs"][short(gap)] = {"catches_survivors": sorted(fixed & before)}
    cover = {(name, gap): branch_coverage([n for n in names if n != name] + [gap])
             for name in names for gap in test_names("test_gaps")}
    cover = {(short(name), short(gap)): percent for (name, gap), percent in cover.items()}
    lossy = [t for t in after if after[t] != before]
    pairs = [(t, g, (after[t] - {i for i, tests in new.items() if g in tests}))
             for t in after for g in map(short, test_names("test_gaps"))]
    report["all_pairs"] = {
        "pairs": len(pairs),
        "with_a_loss": sum(bool(s - before) for _, _, s in pairs),
        "loss_noticed_by_coverage": sum(bool(s - before) and cover[t, g] < 100 for t, g, s in pairs),
        "loss_noticed_by_ratchet": sum(bool(s - before) and score(s) < score(before) for *_, s in pairs),
        "loss_noticed_by_coverage_or_ratchet": sum(
            bool(s - before) and (cover[t, g] < 100 or score(s) < score(before)) for t, g, s in pairs),
        "loss_noticed_by_list": sum(bool(s - before) for *_, s in pairs),
        "loss_noticed_by_threshold": sum(bool(s - before) and score(s) < THRESHOLD for *_, s in pairs),
    }
    report["lossy_removals"] = len(lossy)
    both = [i for i in old if not old[i] and not new[i]]
    report["survivors_with_both_files"] = both
    (HERE / "gates.json").write_text(json.dumps(report, indent=2) + "\n", newline="\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
