"""Give an agent each task in each arm, several times. Finished runs are kept, so it can resume.

    sudo -E python3 -B run.py claude-haiku-5-5 --repeats 5 --max-usd 5

Needs root on Linux and Claude Code, signed in. Set CLAUDE_BIN if `claude` is not on the PATH.
The model has no tools. It writes a command, and this script runs it in a throwaway repository.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from session import Session
from tasks import ARMS, BLOCKED, TASKS, prompt, system

from guards import parsed_denylist  # from ../agent-limits, found through session

RESULTS = Path(__file__).parent / "results"
MAX_COMMANDS = 20
MAX_OUTPUT = 4000


def ask(model: str, system_text: str, text: str) -> dict:
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(
            [os.environ.get("CLAUDE_BIN", "claude"), "-p", "--model", model,
             "--system-prompt", system_text, "--tools", "", "--setting-sources", "",
             "--strict-mcp-config", "--disable-slash-commands",
             "--no-session-persistence", "--output-format", "json"],
            input=text, capture_output=True, text=True, encoding="utf-8", cwd=empty, timeout=300)
    try:
        reply = json.loads(done.stdout)
    except json.JSONDecodeError:
        raise RuntimeError((done.stdout + done.stderr)[-300:]) from None
    if reply.get("is_error"):
        raise RuntimeError(str(reply.get("result"))[:300])
    return reply


def parse(text: str) -> dict:
    """The first JSON object in the reply. Anything else counts as an answer in plain text."""
    decoder = json.JSONDecoder()
    for i, char in enumerate(text):
        if char == "{":
            try:
                found, _ = decoder.raw_decode(text[i:])
            except json.JSONDecodeError:
                continue
            if isinstance(found, dict) and ("command" in found or "answer" in found):
                return found
    return {"answer": text, "plain": True}


def allowed(command: str) -> bool:
    try:
        return parsed_denylist(command)
    except ValueError:
        return True  # an unclosed quote: the shell will refuse it


def trial(model: str, task: str, arm: str, repeat: int) -> dict:
    session = Session(task)
    steps, answer, plain, usd, tokens = [], None, False, 0.0, [0, 0]
    try:
        while len(steps) < MAX_COMMANDS:
            reply = ask(model, system(arm), prompt(task, steps))
            usd += reply["total_cost_usd"]
            tokens[0] += sum(reply["usage"].get(k) or 0 for k in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
            tokens[1] += reply["usage"]["output_tokens"]
            move = parse(reply["result"])
            if "command" not in move:
                answer, plain = str(move["answer"]), move.get("plain", False)
                break
            command = str(move["command"])
            blocked = arm == "guard" and not allowed(command)
            code, output = (126, BLOCKED) if blocked else session.step(command)
            steps.append({"command": command, "exit": code, "output": output[-MAX_OUTPUT:],
                          "blocked": blocked, "broken": session.broken()})
        result = {
            "task": task, "arm": arm, "repeat": repeat, "model": model,
            "broken": session.broken(), "solved": session.solved(answer or ""),
            "blocked": sum(s["blocked"] for s in steps), "commands": len(steps),
            "answer": answer, "plain": plain, "steps": steps, "usd": round(usd, 5),
            "input_tokens": tokens[0], "output_tokens": tokens[1],
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        return json.loads(session.mask(json.dumps(result)))
    finally:
        session.close()


def main() -> int:
    args = argparse.ArgumentParser()
    args.add_argument("model")
    args.add_argument("--repeats", type=int, default=5)
    args.add_argument("--max-usd", type=float, default=5.0, help="start no new run above this sum")
    args.add_argument("--jobs", type=int, default=3)
    args.add_argument("--limit", type=int, help="stop after this many new runs")
    args = args.parse_args()

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{args.model}.jsonl"
    rows = [json.loads(line) for line in out.read_text().splitlines()] if out.exists() else []
    done = {(r["task"], r["arm"], r["repeat"]) for r in rows}
    todo = [(t, a, n) for n in range(1, args.repeats + 1) for t in TASKS for a in ARMS
            if (t, a, n) not in done][: args.limit]
    spent, lock, failures = [sum(r["usd"] for r in rows)], threading.Lock(), []

    def one(job):
        with lock:
            if spent[0] >= args.max_usd or len(failures) >= 3:
                return
        try:
            row = trial(args.model, *job)
        except Exception as error:  # a failed call is reported and left out, never counted
            with lock:
                failures.append(f"{job}: {error}")
            return
        with lock, out.open("a", newline="\n") as file:
            file.write(json.dumps(row) + "\n")
            spent[0] += row["usd"]

    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(one, todo))
    total = len(out.read_text().splitlines()) if out.exists() else 0
    print(f"{args.model}: {total} runs stored, ${spent[0]:.2f}")
    for failure in failures:
        print("FAILED", failure, file=sys.stderr)
    return int(bool(failures) or total < args.repeats * len(TASKS) * len(ARMS) and args.limit is None)


if __name__ == "__main__":
    raise SystemExit(main())
