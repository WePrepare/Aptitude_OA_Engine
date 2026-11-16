"""Server-authoritative section timing (plan 6.4, FR-10.19, EC-10.1, EC-10.3, EC-10.14). Pure: the caller passes `now`.

The clock is the absolute end time, never an accumulated count of ticks, so a throttled or sleeping tab cannot make it
drift: asking "how long is left" at any moment gives the same answer however often it was asked before.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

#: Plan 6.4: a response is accepted up to this long after the section ends, then the door is shut.
GRACE_S = 2


def aware(dt: datetime) -> datetime:
    """Stored times come back naive from SQLite; every one is UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


@dataclass(frozen=True)
class SectionClock:
    started_at: datetime
    duration_s: int

    def __post_init__(self) -> None:
        if self.duration_s <= 0:
            raise ValueError("a section needs a positive duration")

    @property
    def ends_at(self) -> datetime:
        return aware(self.started_at) + timedelta(seconds=self.duration_s)

    def remaining_ms(self, now: datetime) -> int:
        """Milliseconds left, never negative. A resumed or refreshed client gets the true figure (EC-10.1)."""
        return max(int((self.ends_at - aware(now)).total_seconds() * 1000), 0)

    def expired(self, now: datetime) -> bool:
        return aware(now) >= self.ends_at

    def accepts_response(self, now: datetime) -> bool:
        """Open until the end plus the grace (EC-10.14); a laptop asleep past that finds the section already closed."""
        return aware(now) <= self.ends_at + timedelta(seconds=GRACE_S)

    def must_auto_submit(self, now: datetime) -> bool:
        """The server submits at the end whatever the client is doing (EC-10.3)."""
        return self.expired(now)


def disconnect_seconds(drops: list[tuple[datetime, datetime]], clock: SectionClock) -> float:
    """Total time offline inside the section; the clock itself never paused (plan 6.4 default policy)."""
    total = 0.0
    for start, end in drops:
        lo, hi = max(aware(start), aware(clock.started_at)), min(aware(end), clock.ends_at)
        if hi > lo:
            total += (hi - lo).total_seconds()
    return total
