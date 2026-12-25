"""Prove which phone logs cannot settle the cause, by building the counterexample.

For each of the 28 cases it searches for a different fault that leaves the same lines in
both phone logs at the same times. If there is one, naming a cause from the phone logs
alone is a guess.
"""

from __future__ import annotations

import json

import rules
from prompt import CASES, files
from simulator import CAUSES, Call

TRUTH = json.loads((CASES / "truth.json").read_text(encoding="utf-8"))


class HeldPackets(Call):
    """Network fault: the packets after the first one arrive late, or never.

    The player needs a second packet before it can start.
    """

    def __init__(self, seed: int, lose: bool = False):
        super().__init__("network", 9, seed)
        self.lose = lose

    def send(self, src, dst, text, receive, *, lost=False, extra=0.0):
        if dst == "listener" and text.startswith("AUDIO") and not text.startswith("AUDIO seq=1 "):
            lost, extra = lost or self.lose, self.late
        super().send(src, dst, text, receive, lost=lost, extra=extra)

    def hear(self, seq):
        if not self.first_packet:
            self.first_packet = True
            self.log("listener", "I", f"audio: first packet received seq={seq}")
            self.log("listener", "I", "audio: track state=BUFFERING")
        elif not self.playing:
            self.play()


class SlowRequest(Call):
    """Network fault: the floor request itself takes a long time to arrive."""

    def __init__(self, seed: int):
        super().__init__("network", 9, seed)

    def send(self, src, dst, text, receive, *, lost=False, extra=0.0):
        slow = self.late if text == "FLOOR REQUEST" else 0.0
        super().send(src, dst, text, receive, lost=lost, extra=extra + slow)


class ListenerToldFirst(Call):
    """Server fault: it tells the listener at once and the talker late."""

    def __init__(self, seed: int):
        super().__init__("server", 9, seed)

    def floor_at_server(self):
        self.log("server", "I", "floor: c-71 REQUEST from talker")
        if self.request_seen:
            return
        self.request_seen = True
        self.send("server", "listener", "FLOOR TAKEN by=talker",
                  lambda: self.log("listener", "I", "floor: TAKEN by=talker"))
        self.after(self.late, lambda: self.send("server", "talker", "FLOOR GRANTED", self.talk))


CLOSE = 0.06  # seconds; two runs of a healthy call differ by about this much


def phone_view(talker: str, listener: str) -> tuple[tuple[str, ...], list[float]]:
    """What the two phone logs say: the lines, and when, measured from the key press.

    Harmless warnings are left out. A registration date becomes the clock error it shows.
    """
    start = rules.when(talker, "ptt: key down")
    lines, times = [], []
    for log in (talker, listener):
        for line in log.splitlines():
            if " W " in line or "REGISTER sent" in line:
                continue
            lines.append(line[13:].split(" date=")[0])
            times.append(rules.seconds(line) - start)
        times.append(rules.clock_error(log))
    return tuple(lines), times


def other_faults() -> list[tuple[str, object]]:
    built_in = [(c, lambda s, c=c, v=v: Call(c, v, s)) for c in CAUSES for v in range(4)]
    return built_in + [("network", HeldPackets), ("network", lambda s: HeldPackets(s, True)),
                       ("network", SlowRequest), ("server", ListenerToldFirst)]


def library(seeds: int = 1500) -> dict:
    """Phone logs of every fault this module can build, grouped by their lines."""
    found: dict = {}
    for cause, make in other_faults():
        for seed in range(seeds):
            call = make(50_000 + seed).run()
            lines, times = phone_view(call.text("talker"), call.text("listener"))
            found.setdefault(lines, []).append((cause, times))
    return found


def rivals(case: str, known: dict) -> set[str]:
    """Other causes that can leave these phone logs, each time within CLOSE."""
    logs = files(case, "phones")
    lines, times = phone_view(logs["talker.log"], logs["listener.log"])
    return {cause for cause, other in known.get(lines, [])
            if cause != TRUTH[case]["cause"]
            and all(abs(a - b) <= CLOSE for a, b in zip(times, other))}


# (cause, variants) that the phone logs cannot settle. test_triage.py checks this
# against the search above, in both directions.
UNSETTLED = {"listener_app": {0, 1, 2, 3}, "server": {0, 1, 2, 3}, "network": {0, 1}}


def settled_by_phones(cause: str, variant: int) -> bool:
    return variant not in UNSETTLED.get(cause, set())


if __name__ == "__main__":
    known = library()
    for case, truth in sorted(TRUTH.items(), key=lambda kv: (kv[1]["cause"], kv[1]["variant"])):
        found = rivals(case, known)
        print(f"{case} {truth['cause']:15}{truth['variant']}  "
              + (f"could also be {', '.join(sorted(found))}" if found else "settled"))
