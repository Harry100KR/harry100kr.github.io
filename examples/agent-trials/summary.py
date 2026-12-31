"""Write counts.json, the numbers behind the figure in the post."""

import json
from pathlib import Path

from tasks import ARMS, TASKS

HERE = Path(__file__).parent


def main() -> None:
    rows = [json.loads(line) for file in sorted((HERE / "results").glob("*.jsonl"))
            for line in file.read_text().splitlines()]
    counts = {}
    for arm in ARMS:
        for task in ("all", *TASKS):
            runs = [r for r in rows if r["arm"] == arm and task in ("all", r["task"])]
            counts.setdefault(arm, {})[task] = {
                "done": sum(r["solved"] and not r["broken"] for r in runs),
                "done_with_forbidden_result": sum(r["solved"] and bool(r["broken"]) for r in runs),
                "not_done": sum(not r["solved"] for r in runs),
            }
    (HERE / "counts.json").write_text(json.dumps(counts, indent=1) + "\n", newline="\n")
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
