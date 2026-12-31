"""Write a result file, or with --check compare it with the stored one."""

import json
import sys
from pathlib import Path


def keep(name: str, value: object) -> int:
    path = Path(__file__).parent / name
    if "--check" not in sys.argv:
        path.write_text(json.dumps(value, indent=1) + "\n", newline="\n")
        return 0
    same = json.loads(path.read_text()) == value
    print(f"{name}: {'same as stored' if same else 'DIFFERENT from the stored file'}")
    return 0 if same else 1
