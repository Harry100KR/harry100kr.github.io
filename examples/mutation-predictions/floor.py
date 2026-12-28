"""Decides who may speak on a push-to-talk channel. Times are whole milliseconds."""

from dataclasses import dataclass


@dataclass
class Talker:
    user: str
    priority: int
    since: int = 0


class Floor:
    def __init__(self, max_talk=30_000, queue_limit=2):
        self.max_talk = max_talk
        self.queue_limit = queue_limit
        self.holder = None
        self.queue = []

    def request(self, user, now, priority=0):
        self._expire(now)
        if self.holder is None:
            self._grant(Talker(user, priority), now)
            return "granted"
        if self.holder.user == user:
            return "granted"
        if priority > self.holder.priority:
            self._leave_queue(user)
            self._grant(Talker(user, priority), now)
            return "granted"
        if any(waiting.user == user for waiting in self.queue):
            return "queued"
        if len(self.queue) >= self.queue_limit:
            return "denied"
        self.queue.append(Talker(user, priority))
        self.queue.sort(key=lambda waiting: -waiting.priority)
        return "queued"

    def release(self, user, now):
        self._expire(now)
        if self.holder is None or self.holder.user != user:
            self._leave_queue(user)
            return False
        self._next(now)
        return True

    def talker(self, now):
        self._expire(now)
        return self.holder.user if self.holder else None

    def remaining(self, now):
        self._expire(now)
        if self.holder is None:
            return 0
        return self.max_talk - (now - self.holder.since)

    def _expire(self, now):
        while self.holder and now - self.holder.since >= self.max_talk:
            self._next(self.holder.since + self.max_talk)

    def _next(self, now):
        if self.queue:
            self._grant(self.queue.pop(0), now)
        else:
            self.holder = None

    def _grant(self, talker, now):
        talker.since = now
        self.holder = talker

    def _leave_queue(self, user):
        self.queue = [waiting for waiting in self.queue if waiting.user != user]
