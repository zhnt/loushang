"""Single-use consent anchored to one original attachment and two live registrations."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from secrets import compare_digest

from loushang.appserver.handoff.authority import Handoff
from loushang.appserver.observation.authority import RecipientV1
from loushang.appserver.protocol import AppErrorCodeV1, AppServiceError

from . import MuxObservationV1

_PENDING = 60.0
_LIFETIME = 1800.0
_LEASE = 15.0


def _require(value: bool) -> None:
    if not value:
        raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)


class Sharing:
    """Minted by the application owner for one authenticated peer."""

    def __init__(
        self, source: Callable[[str, int], tuple[
            set[Share], Callable[[], object], Callable[[], MuxObservationV1],
        ]], handoff: Handoff,
    ) -> None:
        self.handoff = handoff
        self._source = source

    def propose(
        self, attachment_id: str, generation: int, pid: int,
        sender: bytes, recipient: bytes, challenge: bytes, revoked: Callable[[], None],
    ) -> Share:
        _require(type(pid) is int and pid > 0 and type(generation) is int)
        _require(all(type(k) is bytes and len(k) == 16 for k in (sender, recipient, challenge)))
        group, check, issue = self._source(attachment_id, generation)
        _require(len(group) < 8)
        share = Share(group, check, issue, pid, sender, recipient, challenge, revoked)
        group.add(share)
        return share


class Share:
    def __init__(
        self, group: set[Share], check: Callable[[], object],
        issue: Callable[[], MuxObservationV1], pid: int,
        sender: bytes, recipient: bytes, challenge: bytes, revoked: Callable[[], None],
    ) -> None:
        self._group, self._check, self._issue = group, check, issue
        self._pid, self._challenge, self._revoked = pid, challenge, revoked
        self._registrations = (sender, recipient)
        self._identity: object | None = None
        self._view: MuxObservationV1 | None = None
        self._loop = asyncio.get_running_loop()
        self._limit = self._loop.time() + _PENDING
        self._until = [self._limit, self._limit]
        self._renewed = [float('-inf'), float('-inf')]
        self._expiry = self._loop.call_at(self._limit, self._expire)

    def _expire(self) -> None:
        if self not in self._group:
            return
        when = min(self._limit, *self._until)
        if self._loop.time() >= when:
            self.close()
        else:
            self._expiry = self._loop.call_at(when, self._expire)

    def _live(self) -> None:
        try:
            _require(self in self._group and self._loop.time() < min(self._limit, *self._until))
        except AppServiceError:
            self.close()
            raise

    def bind(self, identity: object, pid: int, registration: bytes) -> RecipientV1:
        self._live()
        _require(self._identity is None and identity is not None and pid == self._pid)
        _require(compare_digest(self._registrations[1], registration))
        self._check()
        self._identity = identity
        return _Recipient(self, identity)

    def approve(self, challenge: bytes) -> None:
        self._live()
        _require(self._identity is not None and self._view is None)
        try:
            _require(compare_digest(challenge, self._challenge))
            self._view = self._issue()
            now = self._loop.time()
            self._limit = now + _LIFETIME
            self._until = [now + _LEASE, now + _LEASE]
            self._expiry.cancel()
            self._expire()
        except BaseException:
            self.close()
            raise

    def renew(self, registration: bytes) -> None:
        self._renew(0, registration)

    def _renew(self, side: int, registration: bytes) -> None:
        self._live()
        now = self._loop.time()
        _require(self._view is not None and now - self._renewed[side] >= 1)
        _require(compare_digest(registration, self._registrations[side]))
        self._check()
        self._renewed[side] = now
        self._until[side] = now + _LEASE

    def close(self) -> None:
        if self in self._group:
            self._group.remove(self)
            self._expiry.cancel()
            if self._view is not None:
                self._view.close()
                self._view = None
            self._revoked()


class _Recipient:
    def __init__(self, share: Share, identity: object) -> None:
        self._share, self._identity = share, identity

    def read(self) -> tuple[int, ...]:
        share = self._share
        share._live()
        if share._identity is not self._identity or share._view is None:
            raise AppServiceError(AppErrorCodeV1.PERMISSION_DENIED)
        return share._view.read()

    def renew(self, registration: bytes) -> None:
        _require(self._share._identity is self._identity)
        self._share._renew(1, registration)

    def close(self) -> None:
        if self._share._identity is self._identity:
            self._share.close()
