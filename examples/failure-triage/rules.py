"""Triage without a model: measure each step of the call and name the slow one."""

from __future__ import annotations

import re

SLOW = 0.5  # seconds; a healthy step takes less than 0.1
UNSURE = "not_enough_evidence"


def seconds(line: str) -> float:
    h, m, s = line[:12].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def when(log: str, text: str) -> float | None:
    return next((seconds(l) for l in log.splitlines() if text in l), None)


def gap(start: float | None, end: float | None) -> float:
    """A step that never finished counts as endless."""
    return float("inf") if start is None or end is None else end - start


def clock_error(log: str) -> float:
    line = next(l for l in log.splitlines() if "200 OK" in l)
    return seconds(line) - seconds(re.search(r"date=(\S+)", line)[1])


def triage(files: dict[str, str]) -> str:
    talker, listener = files.get("talker.log"), files.get("listener.log")
    server, packets = files.get("server.log"), files.get("packets.txt")
    if talker is None:
        return UNSURE

    if abs(clock_error(listener) - clock_error(talker)) > SLOW:
        return "test_clock"
    if re.search(r"INVITE.*(audio .*)", talker)[1] != re.search(r"INVITE.*(audio .*)", listener)[1]:
        return "media_config"
    if "QUEUED" in talker:
        return "leftover_state"

    request = when(talker, "REQUEST sent")
    granted = when(talker, "floor: GRANTED")
    sent = when(talker, "first packet sent")
    received = when(listener, "first packet received")
    if gap(when(talker, "key down"), request) > SLOW or gap(granted, sent) > SLOW:
        return "talker_app"
    if gap(sent, received) > SLOW:
        return "network"
    if gap(received, when(listener, "state=PLAYING")) > SLOW:
        return "listener_app"
    if gap(when(listener, "TAKEN"), granted) > SLOW:
        return "network"  # the listener heard about the grant long before the talker

    # The grant was late for both phones. Only the server side can say why.
    if server is None:
        return UNSURE
    if gap(when(server, "REQUEST from talker"), when(server, "GRANTED to talker")) > SLOW:
        return "server"
    out = {l.split()[1]: seconds(l) for l in packets.splitlines() if " out " in l}
    into = {l.split()[1]: seconds(l) for l in packets.splitlines() if " in " in l}
    floor = [l.split()[1] for l in packets.splitlines() if " out " in l and "FLOOR" in l]
    if any(gap(out[n], into.get(n)) > SLOW for n in floor):
        return "network"
    return UNSURE
