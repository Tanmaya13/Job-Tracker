from dataclasses import dataclass
from datetime import date, timedelta

from applications.models import HuntSettings


@dataclass(frozen=True)
class HuntCountdown:
    hunt_start: date | None
    days_since_hunt: int | None
    last_working_day: date | None
    notice_state: str  # "not_resigned" | "serving" | "served"
    days_remaining: int | None  # calendar days, LWD - today
    working_days_remaining: int | None  # Mon-Fri dates d with today < d <= LWD
    progress_pct: int  # 0..100, floor
    total_days: int | None = None  # notice length actually used for progress


def _working_days_between(today: date, last_day: date) -> int:
    """Count Mon-Fri dates d with today < d <= last_day."""
    total_days = (last_day - today).days
    if total_days <= 0:
        return 0
    full_weeks, extra = divmod(total_days, 7)
    count = full_weeks * 5
    for offset in range(1, extra + 1):
        if (today + timedelta(days=full_weeks * 7 + offset)).weekday() < 5:
            count += 1
    return count


def compute_countdown(s: HuntSettings, earliest_applied: date | None, today: date) -> HuntCountdown:
    hunt_start = s.hunt_start_date or earliest_applied
    days_since_hunt = max((today - hunt_start).days, 0) if hunt_start else None

    notice_days = s.notice_period_days
    resignation = s.resignation_date
    override = s.last_working_day_override

    if override:
        lwd = override
    elif resignation:
        lwd = resignation + timedelta(days=notice_days - 1)
    else:
        lwd = None

    if lwd is None:
        return HuntCountdown(hunt_start, days_since_hunt, None, "not_resigned", None, None, 0)

    if resignation:
        notice_start = resignation
        total = (lwd - resignation).days + 1
    else:
        notice_start = lwd - timedelta(days=notice_days - 1)
        total = notice_days

    if today > lwd:
        return HuntCountdown(hunt_start, days_since_hunt, lwd, "served", None, None, 100, total)

    progress = (100 * (today - notice_start).days) // total if total > 0 else 0
    progress = max(0, min(100, progress))
    return HuntCountdown(
        hunt_start,
        days_since_hunt,
        lwd,
        "serving",
        (lwd - today).days,
        _working_days_between(today, lwd),
        progress,
        total,
    )
