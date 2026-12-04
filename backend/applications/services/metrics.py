from collections import defaultdict
from datetime import date, datetime, timedelta

from django.utils import timezone

from applications.models import Application, Interview, Offer
from jobtracker.scoping import owned_by
from applications.status import IN_PROGRESS, Status, rank

_RANK_APPLIED = rank(Status.APPLIED)
_RANK_SCREENING = rank(Status.SCREENING)
FUNNEL_STAGES = [Status.APPLIED, Status.SCREENING, Status.TECHNICAL, Status.HR_FINAL, Status.OFFER]
BREAKDOWN = [
    ("in_progress", "In progress", {Status.APPLIED.value, Status.SCREENING.value}),
    ("interviewing", "Interviewing", {Status.TECHNICAL.value, Status.HR_FINAL.value, Status.OFFER.value}),
    ("accepted", "Accepted", {Status.ACCEPTED.value}),
    ("rejected", "Rejected", {Status.REJECTED.value}),
    ("withdrawn", "Withdrawn", {Status.WITHDRAWN.value}),
    ("ghosted", "Ghosted", {Status.GHOSTED.value}),
]


# ---- pure helpers ---------------------------------------------------------

def _changes(app, as_of=None):
    """Status changes in chronological order, optionally only those up to as_of."""
    changes = sorted(app.status_changes.all(), key=lambda c: (c.changed_at, c.pk))
    if as_of is not None:
        changes = [c for c in changes if c.changed_at <= as_of]
    return changes


def _is_responding(status):
    r = rank(status)
    return status == Status.REJECTED or (r is not None and r >= _RANK_SCREENING)


def classify(app, as_of=None):
    """Describe what an app reached (from its status history up to as_of), computed once."""
    statuses = {c.to_status for c in _changes(app, as_of)}
    top = max((r for r in map(rank, statuses) if r is not None), default=-1)
    responded = top >= _RANK_SCREENING or Status.REJECTED in statuses
    applied = top >= _RANK_APPLIED or bool(statuses & {Status.REJECTED, Status.GHOSTED})
    withdrawn_silent = Status.WITHDRAWN in statuses and not responded
    return {
        "top_rank": top,
        "applied": applied and not withdrawn_silent,
        "responded": responded,
        "callback": top >= _RANK_SCREENING,
    }


def _pct(num, den):
    return None if not den else num / den * 100


def _prefetched(apps):
    return apps.prefetch_related("status_changes")


def _monday(d: date) -> date:
    return d - timedelta(days=d.weekday())


def _local_date(dt: datetime) -> date:
    return timezone.localdate(dt)


def _week_count(dts, week_start):
    end = week_start + timedelta(days=7)
    return sum(1 for dt in dts if week_start <= _local_date(dt) < end)


# ---- public API -----------------------------------------------------------

def response_rate(apps, *, as_of=None):
    applied = [f for f in (classify(a, as_of) for a in _prefetched(apps)) if f["applied"]]
    return _pct(sum(f["responded"] for f in applied), len(applied))


def callback_by_source(apps):
    groups = defaultdict(list)
    for a in _prefetched(apps):
        f = classify(a)
        if f["applied"]:
            groups[a.source].append(f)
    rows = [
        {
            "source": src,
            "label": Application.Source(src).label,
            "rate": _pct(sum(f["callback"] for f in fs), len(fs)),
            "applied": len(fs),
        }
        for src, fs in groups.items()
    ]
    rows.sort(key=lambda r: (r["rate"] is None, -(r["rate"] or 0), r["source"]))
    return rows


def weekly_applications(apps, *, today: date, weeks: int = 8):
    first = _monday(today) - timedelta(weeks=weeks - 1)
    starts = [first + timedelta(weeks=i) for i in range(weeks)]
    applied = dict.fromkeys(starts, 0)
    responses = dict.fromkeys(starts, 0)
    for a in _prefetched(apps):
        if a.date_applied and _monday(a.date_applied) in applied:
            applied[_monday(a.date_applied)] += 1
        first_resp = next((c for c in _changes(a) if _is_responding(c.to_status)), None)
        if first_resp:
            wk = _monday(_local_date(first_resp.changed_at))
            if wk in responses:
                responses[wk] += 1
    return [{"week_start": s, "applied": applied[s], "responses": responses[s]} for s in starts]


def funnel(apps):
    tops = [classify(a)["top_rank"] for a in _prefetched(apps)]
    return [
        {"status": s.value, "label": s.label, "count": sum(1 for t in tops if t >= rank(s))}
        for s in FUNNEL_STAGES
    ]


def status_breakdown(apps):
    counts = defaultdict(int)
    for status in apps.values_list("status", flat=True):
        counts[status] += 1
    return [
        {"key": key, "label": label, "count": sum(counts[s] for s in members)}
        for key, label, members in BREAKDOWN
    ]


def avg_days_per_stage(apps):
    durations = defaultdict(list)
    for a in _prefetched(apps):
        changes = _changes(a)
        for cur, nxt in zip(changes, changes[1:]):
            durations[cur.to_status].append((nxt.changed_at - cur.changed_at).total_seconds() / 86400)
    return {s: round(sum(v) / len(v), 1) for s, v in durations.items()}


def kpis(owner, *, now: datetime):
    apps = owned_by(Application.objects.all(), owner)
    today = _local_date(now)
    this_week = _monday(today)
    interviews = list(Interview.objects.filter(application__owner=owner).values_list("scheduled_at", flat=True))

    rate_now = response_rate(apps, as_of=now)
    rate_before = response_rate(apps, as_of=now - timedelta(days=7))
    delta = None if rate_now is None or rate_before is None else round(rate_now - rate_before, 1)

    deadlines = Offer.objects.filter(
        application__owner=owner, application__status=Status.OFFER, decision_deadline__gte=today
    ).values_list("decision_deadline", flat=True)
    nearest = min(deadlines, default=None)

    return {
        "active": apps.filter(status__in=IN_PROGRESS).count(),
        "applied_this_week": apps.filter(
            date_applied__gte=this_week, date_applied__lt=this_week + timedelta(days=7)
        ).count(),
        "interviews_this_week": _week_count(interviews, this_week),
        "interviews_last_week": _week_count(interviews, this_week - timedelta(days=7)),
        "response_rate": rate_now,
        "response_rate_delta": delta,
        "offers": apps.filter(status=Status.OFFER).count(),
        "next_decision_days": None if nearest is None else (nearest - today).days,
    }
