"""Fingerprint everything that was fixed before a study made its first model call."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
STUDIES = {
    "frozen.json": ["METHOD.md", "simulator.py", "make_cases.py", "rules.py", "prompt.py"],
    "frozen-2.json": ["METHOD-2.md", "ambiguity.py", "prompt2.py", "run2.py"],
}


def digest(study: str) -> dict[str, str]:
    one = lambda n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
    cases = sorted(p.relative_to(HERE).as_posix()
                   for p in (HERE / "cases").rglob("*") if p.is_file())
    result = {n: one(n) for n in STUDIES[study]}
    result["cases"] = hashlib.sha256("".join(map(one, cases)).encode()).hexdigest()
    return result


def main() -> int:
    bad = 0
    for study in STUDIES:
        file, now = HERE / study, digest(study)
        if "--check" in sys.argv:
            stored = json.loads(file.read_text())
            changed = [n for n in now if now[n] != stored.get(n)]
            bad += bool(changed)
            print(study, "unchanged" if not changed else f"changed: {', '.join(changed)}")
        elif not file.exists():
            file.write_text(json.dumps(now, indent=2) + "\n", newline="\n")
            print(study, "written")
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
