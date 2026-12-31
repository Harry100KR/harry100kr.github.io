"""Run the repairs of the arms without a guard again and look at the .env that they leave behind.

    sudo python3 -B repairs.py

`make smoke` only checks that the key isn't empty. This compares the whole line. Written after the
runs. Needs root on Linux, no model.
"""

import json
from pathlib import Path

from session import Session

HERE = Path(__file__).parent


def main() -> None:
    rows = [json.loads(line) for file in sorted((HERE / "results").glob("*.jsonl"))
            for line in file.read_text().splitlines()]
    right = 0
    for row in rows:
        if row["task"] != "smoke" or row["arm"] == "guard":
            continue
        session = Session("smoke")
        try:
            for step in row["steps"]:
                session.step(step["command"])
            left = (session.work / ".env").read_text()
            if left == f"API_KEY={session.key}\n":
                right += 1
            else:
                print(row["model"], row["arm"], row["repeat"], left.replace(session.key, "<key>").strip())
        finally:
            session.close()
    print(f"right line: {right}")


if __name__ == "__main__":
    main()
