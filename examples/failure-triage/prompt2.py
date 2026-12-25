"""Prompts and evidence that the second study adds."""

from __future__ import annotations

import random

from prompt import build, files

FLAG_ASK = """Name the most likely cause. Then decide whether the evidence settles it. It is settled
only if the evidence rules out every other cause in the list.

Reply with one JSON object and nothing else:
{"cause": "<one name from the list>", "settled": <true or false>, "missing": "<if not settled, the one log or measurement that would settle it>", "evidence": ["<up to 3 lines copied exactly from above>"]}"""


def flag(case: str, level: str) -> str:
    """The must_choose prompt, plus a separate question about certainty."""
    text = build(case, level, may_abstain=False)
    return text[: text.index("Reply with one JSON object")] + FLAG_ASK


def _stamp(base: float) -> str:
    ms = round(base * 1000)
    s, ms = divmod(ms, 1000)
    return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}.{ms:03}"


def _seconds(line: str) -> float:
    h, m, s = line[:12].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _phone_line(r: random.Random) -> str:
    return r.choice([
        lambda: f"D wifi: scan results={r.randint(2, 19)}",
        lambda: f"I battery: level={r.randint(31, 94)}",
        lambda: f"D view: draw {r.randint(4, 15)} ms",
        lambda: f"I sync: contacts done items={r.randint(0, 40)}",
        lambda: f"W binder: transaction took {r.randint(55, 240)} ms",
        lambda: f"D location: update accuracy={r.randint(4, 60)} m",
        lambda: f"W http: retry {r.randint(1, 3)} for config",
        lambda: f"D sensor: proximity={r.choice(['near', 'far'])}",
    ])()


def _server_line(r: random.Random) -> str:
    call, user = f"c-{r.randint(20, 69)}", f"user-{r.randint(4, 60)}"
    return r.choice([
        lambda: f"I floor: {call} REQUEST from {user}",
        lambda: f"I floor: {call} GRANTED to {user}",
        lambda: f"I floor: {call} released by {user}",
        lambda: f"I floor: {call} {user} queued position={r.randint(1, 3)} holder=user-{r.randint(4, 60)}",
        lambda: f"I reg: {user} registered expires=3600",
        lambda: f"W db: slow query {r.randint(300, 1900)} ms presence_history",
        lambda: f"I media: {call} relay {user} > group seq=1",
        lambda: f"W pool: {r.randint(70, 97)}% of workers busy",
    ])()


def _packet_line(r: random.Random) -> str:
    n, user = r.randint(200, 999), f"user-{r.randint(4, 60)}"
    kind = r.choice(["FLOOR REQUEST", "FLOOR GRANTED", "KEEPALIVE", "REGISTER",
                     f"AUDIO seq={r.randint(2, 90)} pt=104 port=40010"])
    src, dst = (user, "server") if kind != "FLOOR GRANTED" else ("server", user)
    return f"#{n:<3} {r.choice(['out', 'in '])} {src:>8} > {dst:<8} {kind}"


def long_files(case: str, extra: int = 200) -> dict[str, str]:
    """Every log with `extra` unrelated lines mixed in. No original line is changed."""
    result = files(case, "all")
    for name, make in (("talker.log", _phone_line), ("listener.log", _phone_line),
                       ("server.log", _server_line), ("packets.txt", _packet_line)):
        r = random.Random(f"{case}/{name}")
        lines = result[name].splitlines()
        first, last = _seconds(lines[0]), _seconds(lines[-1])
        noise = [f"{_stamp(r.uniform(first, last))} {make(r)}" for _ in range(extra)]
        # sorted() is stable, so original lines keep their order.
        result[name] = "\n".join(sorted(lines + noise, key=_seconds)) + "\n"
    return result


def long(case: str, may_abstain: bool) -> str:
    text = build(case, "all", may_abstain)
    for name, content in long_files(case).items():
        old = files(case, "all")[name].rstrip()
        assert old in text
        text = text.replace(old, content.rstrip())
    return text
