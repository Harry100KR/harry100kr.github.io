"""A push-to-talk call in virtual time, with one fault injected.

Three nodes (talker, listener, server) exchange messages over a simulated
network. Time is a number on a heap, so the same seed always writes the same
logs. Nothing here comes from a real product or a real call.
"""

from __future__ import annotations

import heapq
import random
from dataclasses import dataclass, field

LIMIT = 1.0  # seconds from key press to first audio
FRAME = 0.06  # one audio packet every 60 ms
RETRY = 1.2  # the talker repeats an unanswered floor request after this long
KEY_DOWN = 4.0
KEY_UP = 7.0

CAUSES = {
    "talker_app": "The talker app was late to ask for the floor or to send audio.",
    "server": "The server was slow to handle the floor request.",
    "network": "The network lost or delayed packets.",
    "leftover_state": "An earlier test left the floor taken.",
    "listener_app": "The listener app got the audio but played it late or never.",
    "test_clock": "The call was fine. The two device clocks disagreed, so the test measured wrongly.",
    "media_config": "The two sides were set up with audio settings that do not match.",
}


@dataclass(order=True)
class Event:
    at: float
    order: int
    run: object = field(compare=False)


class Call:
    """One call. `cause` and `variant` choose the fault, `cause=None` is healthy."""

    def __init__(self, cause: str | None, variant: int, seed: int):
        self.cause, self.variant = cause, variant
        self.rng = random.Random(seed)
        self.now, self.heap, self.count = 0.0, [], 0
        self.logs = {"talker": [], "listener": [], "server": []}
        self.packets: list[tuple[float, str]] = []
        self.number = 0
        self.base = 10 * 3600 + self.rng.randrange(3600)
        # Every device clock is a little off, in every case.
        self.offset = {n: self.rng.uniform(-0.012, 0.012) for n in self.logs}
        self.late = self.rng.uniform(1.05, 1.75)
        if cause == "test_clock":
            self.offset["listener"] += self.late
        self.granted = self.queued_up = self.first_packet = self.playing = False
        self.request_seen = False

    # -- time, logs and network ------------------------------------------------

    def after(self, delay: float, run) -> None:
        self.count += 1
        heapq.heappush(self.heap, Event(self.now + delay, self.count, run))

    def clock(self, at: float, node: str | None = None) -> str:
        ms = round((self.base + at + (self.offset[node] if node else 0)) * 1000)
        s, ms = divmod(ms, 1000)
        return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}.{ms:03}"

    def log(self, node: str, level: str, text: str) -> None:
        self.logs[node].append((self.now, f"{self.clock(self.now, node)} {level} {text}"))

    def fault(self, cause: str, *variants: int) -> bool:
        return self.cause == cause and self.variant in variants

    def send(self, src: str, dst: str, text: str, receive, *, lost=False, extra=0.0):
        self.number += 1
        n, line = self.number, f"{src:>8} > {dst:<8} {text}"
        self.packets.append((self.now, f"{self.clock(self.now)} #{n:<3} out {line}"))
        if lost:
            return
        delay = self.rng.uniform(0.018, 0.035) + extra

        def arrive():
            self.packets.append((self.now, f"{self.clock(self.now)} #{n:<3} in  {line}"))
            receive()

        self.after(delay, arrive)

    # -- the call --------------------------------------------------------------

    def run(self) -> "Call":
        for i, node in enumerate(("listener", "talker")):
            self.after(0.1 + i * 0.2, lambda node=node: self.register(node))
        self.after(2.0, self.invite)
        self.after(KEY_DOWN, self.key_down)
        self.after(KEY_UP, self.key_up)
        self.noise()
        while self.heap:
            event = heapq.heappop(self.heap)
            self.now = event.at
            event.run()
        return self

    def register(self, node: str) -> None:
        self.log(node, "I", "reg: REGISTER sent")

        def reply():
            self.log("server", "I", f"reg: {node} registered expires=3600")
            date = self.clock(self.now, "server")
            self.send("server", node, f"200 REGISTER date={date}",
                      lambda: self.log(node, "I", f"reg: 200 OK expires=3600 date={date}"))

        self.send(node, "server", "REGISTER", reply)

    def invite(self) -> None:
        mismatch = self.cause == "media_config"
        offer = {"pt": 104, "port": 40010}
        answer = dict(offer)
        if mismatch:
            key = "pt" if self.variant in (0, 1) else "port"
            answer[key] += 2 if self.variant in (0, 2) else 6
        self.expected, self.offer = answer, offer
        show = lambda m: f"audio pt={m['pt']} port={m['port']}"
        self.log("talker", "I", f"call: INVITE sent {show(offer)}")

        def at_server():
            self.log("server", "I", f"call: c-71 INVITE talker {show(offer)}")
            self.send("server", "listener", f"INVITE {show(offer)}", at_listener)

        def at_listener():
            # The listener opens what it was configured with, not what was offered.
            self.log("listener", "I", f"call: INVITE received, media open {show(answer)}")
            self.send("listener", "server", "200 INVITE", back)

        def back():
            self.log("server", "I", "call: c-71 established")
            self.send("server", "talker", "200 INVITE",
                      lambda: self.log("talker", "I", "call: established"))

        self.send("talker", "server", f"INVITE {show(offer)}", at_server)

    def key_down(self) -> None:
        self.log("talker", "I", "ptt: key down")
        self.pressed = self.clock(self.now, "talker")
        self.pressed_at = self.now + self.offset["talker"]
        wait = self.late if self.fault("talker_app", 0, 1) else self.rng.uniform(0.01, 0.04)
        self.after(wait, lambda: self.floor_request(1))

    def floor_request(self, attempt: int) -> None:
        if self.granted or self.queued_up or self.now > KEY_UP:
            return
        self.log("talker", "I", f"floor: REQUEST sent attempt={attempt}")
        lost = attempt == 1 and self.fault("network", 0)
        self.send("talker", "server", "FLOOR REQUEST", self.floor_at_server, lost=lost)
        self.after(RETRY, lambda: self.floor_request(attempt + 1))

    def floor_at_server(self) -> None:
        self.log("server", "I", "floor: c-71 REQUEST from talker")
        if self.request_seen:
            return  # a repeat of a request that is being handled or was granted
        self.request_seen = True
        if self.cause == "leftover_state":
            holder = "user-3"
            self.log("server", "I", f"floor: c-71 talker queued position=1 holder={holder}")
            self.send("server", "talker", "FLOOR QUEUED position=1", self.queued)

            def free():
                self.log("server", "I", f"floor: c-71 holder={holder} hold time over")
                self.grant()

            self.after(self.late, free)
            return
        slow = self.cause == "server"
        self.after(self.late if slow else self.rng.uniform(0.004, 0.015), self.grant)

    def queued(self) -> None:
        self.queued_up = True
        self.log("talker", "I", "floor: QUEUED position=1")

    def grant(self) -> None:
        self.log("server", "I", "floor: c-71 GRANTED to talker")
        extra = self.late if self.fault("network", 1) else 0.0
        self.send("server", "talker", "FLOOR GRANTED", self.talk, extra=extra)
        self.send("server", "listener", "FLOOR TAKEN by=talker",
                  lambda: self.log("listener", "I", "floor: TAKEN by=talker"))

    def talk(self) -> None:
        self.granted = True
        self.log("talker", "I", "floor: GRANTED")
        if self.fault("talker_app", 3):
            self.log("talker", "I", "audio: capture state=STARTING")
            return
        wait = self.late if self.fault("talker_app", 2) else self.rng.uniform(0.01, 0.03)
        if self.fault("talker_app", 2):
            self.log("talker", "I", "audio: capture state=STARTING")

        def start():
            self.log("talker", "I", "audio: capture state=RECORDING")
            self.audio(1)

        self.after(wait, start)

    def audio(self, seq: int) -> None:
        if self.now > KEY_UP or seq > 12:
            return  # twelve packets are enough to see a stream
        text = f"AUDIO seq={seq} pt={self.offer['pt']} port={self.offer['port']}"
        if seq == 1:
            self.log("talker", "I", "audio: first packet sent seq=1")
        late = self.late if self.fault("network", 2) else 0.0
        lost = self.fault("network", 3) or seq == self.lost_seq

        def relay():
            if seq == 1:
                self.log("server", "I", "media: c-71 relay talker > listener seq=1")
            self.send("server", "listener", text, lambda: self.hear(seq), lost=lost, extra=late)

        self.send("talker", "server", text, relay)
        self.after(FRAME, lambda: self.audio(seq + 1))

    def hear(self, seq: int) -> None:
        if self.expected != self.offer:
            return  # nothing is open for this payload type or port
        if self.first_packet:
            return
        self.first_packet = True
        self.log("listener", "I", f"audio: first packet received seq={seq}")
        self.log("listener", "I", "audio: track state=BUFFERING")
        if self.fault("listener_app", 3):
            return
        wait = self.late if self.cause == "listener_app" else self.rng.uniform(0.06, 0.09)
        self.after(wait, self.play)

    def play(self) -> None:
        self.playing = True
        self.log("listener", "I", "audio: track state=PLAYING")
        self.heard = self.clock(self.now, "listener")
        self.heard_at = self.now + self.offset["listener"]

    def key_up(self) -> None:
        self.log("talker", "I", "ptt: key up")
        self.log("talker", "I", "floor: RELEASE sent")
        self.send("talker", "server", "FLOOR RELEASE",
                  lambda: self.log("server", "I", "floor: c-71 released by talker"))
        self.after(0.5, lambda: self.log("listener", "I", "call: ended"))

    # -- lines that look suspicious and are harmless, in every case ------------

    def noise(self) -> None:
        r = self.rng
        self.lost_seq = r.choice([None, 5, 7, 9])  # one lost packet mid-stream
        pool = [
            (r.uniform(2.6, 3.6), "talker", f"main: skipped {r.randint(31, 64)} frames"),
            (r.uniform(2.6, 3.6), "talker", f"gc: paused {r.randint(60, 140)} ms"),
            (r.uniform(2.6, 3.6), "server", f"db: slow query {r.randint(420, 900)} ms presence_history"),
            (r.uniform(4.0, 4.4), "server", f"pool: {r.randint(81, 93)}% of workers busy"),
            (r.uniform(2.6, 3.6), "listener", "power: battery saver on"),
            (r.uniform(2.6, 3.6), "listener", f"wifi: rssi {-r.randint(71, 79)} dBm"),
        ]
        for at, node, text in r.sample(pool, 3):
            self.after(at, lambda node=node, text=text: self.log(node, "W", text))

    # -- what the test sees ----------------------------------------------------

    @property
    def measured(self) -> float | None:
        """Key press to first audio, from the two device logs, as the test reads it."""
        if not self.playing or self.heard_at - self.pressed_at > KEY_UP - KEY_DOWN:
            return None
        return self.heard_at - self.pressed_at

    @property
    def passed(self) -> bool:
        return self.measured is not None and self.measured <= LIMIT

    def text(self, node: str) -> str:
        return "\n".join(line for _, line in self.logs[node])

    def trace(self) -> str:
        ordered = sorted(self.packets, key=lambda p: p[0])
        return "\n".join(line for _, line in ordered)
