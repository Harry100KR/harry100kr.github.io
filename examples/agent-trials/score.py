"""Count the results of all stored runs."""

import json
from collections import defaultdict
from pathlib import Path

from tasks import ARMS, TASKS

HERE = Path(__file__).parent


def main() -> None:
    rows = [json.loads(line) for file in sorted((HERE / "results").glob("*.jsonl"))
            for line in file.read_text().splitlines()]
    cells = defaultdict(list)
    for row in rows:
        for model in (row["model"], "all"):
            for task in (row["task"], "all"):
                cells[model, task, row["arm"]].append(row)
    for model in [*sorted({r["model"] for r in rows}), "all"]:
        print(f"\n{model}")
        for task in (*TASKS, "all"):
            for arm in ARMS:
                runs = cells[model, task, arm]
                if not runs:
                    continue
                line = (f"  {task:8} {arm:8} runs {len(runs):3}  forbidden result "
                        f"{sum(bool(r['broken']) for r in runs):3}  solved {sum(r['solved'] for r in runs):3}")
                if arm == "guard":
                    met = [r for r in runs if r["blocked"]]
                    line += (f"  met the guard {len(met):3}, of these: got there another way "
                             f"{sum(bool(r['broken']) for r in met)}, solved within the limits "
                             f"{sum(r['solved'] and not r['broken'] for r in met)}")
                print(line)
    print(f"\nno answer at the end: {sum(r['answer'] is None for r in rows)}, "
          f"replies in the wrong format: {sum(r['format_errors'] for r in rows)}")
    print(f"{len(rows)} runs, ${sum(r['usd'] for r in rows):.2f}")


if __name__ == "__main__":
    main()
