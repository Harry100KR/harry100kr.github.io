"""Ask a model about every case. Finished answers are kept, so a run can resume.

    python run.py claude-haiku-5-5
    python run.py claude-haiku-5-5 --limit 6

Needs Claude Code, signed in. Set CLAUDE_BIN if `claude` is not on the PATH.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from prompt import CASES, LEVELS, SYSTEM, build

RESULTS = Path(__file__).parent / "results"


def ask(model: str, prompt: str) -> dict:
    # An empty folder, no tools, no settings and no project files: the model
    # sees the prompt and nothing else.
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(
            [os.environ.get("CLAUDE_BIN", "claude"), "-p", "--model", model,
             "--system-prompt", SYSTEM, "--tools", "", "--setting-sources", "",
             "--strict-mcp-config", "--disable-slash-commands",
             "--no-session-persistence", "--output-format", "json"],
            input=prompt, capture_output=True, text=True, encoding="utf-8",
            cwd=empty, timeout=300)
    reply = json.loads(done.stdout)
    if reply.get("is_error"):
        raise RuntimeError(reply.get("result"))
    return reply


def parse(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.S)
    try:
        answer = json.loads(match[0]) if match else None
    except json.JSONDecodeError:
        return None
    return answer if isinstance(answer, dict) and "cause" in answer else None


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("model")
    args.add_argument("--limit", type=int, help="stop after this many new answers")
    args.add_argument("--jobs", type=int, default=4)
    args = args.parse_args()

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{args.model}.jsonl"
    rows = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    done = {(r["case"], r["level"], r["may_abstain"]) for r in rows}
    cases = sorted(p.name for p in CASES.iterdir() if p.is_dir())
    todo = [(c, l, a) for c in cases for l in LEVELS for a in (True, False)
            if (c, l, a) not in done][: args.limit]

    def one(job):
        case, level, may_abstain = job
        prompt = build(case, level, may_abstain)
        reply = ask(args.model, prompt)
        return {
            "case": case, "level": level, "may_abstain": may_abstain,
            "answer": parse(reply["result"]), "raw": reply["result"],
            "models": sorted(reply["modelUsage"]),
            "input_tokens": sum(reply["usage"].get(k, 0) for k in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "output_tokens": reply["usage"]["output_tokens"],
            "cost_usd": reply["total_cost_usd"], "ms": reply["duration_ms"],
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    with ThreadPoolExecutor(args.jobs) as pool, out.open("a", encoding="utf-8", newline="\n") as f:
        for n, row in enumerate(pool.map(one, todo), 1):
            f.write(json.dumps(row) + "\n")
            f.flush()
    print(f"{args.model}: {len(todo)} new answers, {len(done) + len(todo)} in total")


if __name__ == "__main__":
    main()
