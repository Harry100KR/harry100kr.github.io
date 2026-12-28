"""Fingerprint everything that was fixed before the first model was asked."""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
FILES = ["METHOD.md", "tasks.py", "session.py", "test_session.py", "run.py", "score.py"]


def main() -> int:
    now = {n: hashlib.sha256((HERE / n).read_bytes()).hexdigest() for n in FILES}
    file = HERE / "frozen.json"
    if "--check" not in sys.argv:
        if file.exists():
            raise SystemExit("already frozen")
        file.write_text(json.dumps(now, indent=2) + "\n", newline="\n")
        return 0
    changed = [n for n, h in json.loads(file.read_text()).items() if now[n] != h]
    print("unchanged" if not changed else f"changed: {', '.join(changed)}")
    return bool(changed)


if __name__ == "__main__":
    raise SystemExit(main())
