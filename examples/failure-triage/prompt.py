"""The exact text each model sees. No case names, no hints about the fault."""

from __future__ import annotations

import random
from pathlib import Path

from simulator import CAUSES

CASES = Path(__file__).parent / "cases"
LEVELS = {
    "ci": ["ci.log"],
    "phones": ["ci.log", "talker.log", "listener.log"],
    "all": ["ci.log", "talker.log", "listener.log", "server.log", "packets.txt"],
}
TITLES = {
    "ci.log": "CI log",
    "talker.log": "Talker phone log",
    "listener.log": "Listener phone log",
    "server.log": "Server log",
    "packets.txt": "Packet capture",
}
UNSURE = "not_enough_evidence"

SYSTEM = "You are an engineer who finds out why an automated test failed."

BACKGROUND = """\
A push-to-talk test uses two phones, a talker and a listener, and one server.
Both phones register. The talker calls the listener through the server. The
tester presses the talk key. The talker app asks the server for the floor, which
is the right to speak. The server grants it to the talker and tells the listener
that the floor is taken. The talker app then records and sends audio. The server
relays it and the listener app plays it. The test passes if the listener starts
playing within 1.0 second of the key press.

Each phone and the server write their logs with their own clock. "date" in a
registration reply is the server's clock when it answered. In the packet capture,
one clock covers the whole network, "out" is a packet leaving a node and "in" is
the same packet arriving. The talker repeats a floor request that has no answer
after 1.2 seconds. The capture shows the first twelve audio packets."""


def files(case: str, level: str) -> dict[str, str]:
    return {n: (CASES / case / n).read_text(encoding="utf-8") for n in LEVELS[level]}


def build(case: str, level: str, may_abstain: bool) -> str:
    causes = [f"- {name}: {text}" for name, text in CAUSES.items()]
    # Same shuffle for one case at every level, so only the evidence changes.
    random.Random(case).shuffle(causes)
    if may_abstain:
        causes.append(f"- {UNSURE}: The evidence below fits two or more of these causes, "
                      "so naming one would be a guess.")
    evidence = "\n\n".join(f"<{TITLES[n]}>\n{text.rstrip()}\n</{TITLES[n]}>"
                           for n, text in files(case, level).items())
    return f"""{BACKGROUND}

This test failed. Exactly one of these causes made it fail:
{chr(10).join(causes)}

{evidence}

Reply with one JSON object and nothing else:
{{"cause": "<one name from the list>", "confidence": <0 to 100, the chance that your cause is right>, "evidence": ["<up to 3 lines copied exactly from above>"]}}"""
