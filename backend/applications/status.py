from django.db import models


class Status(models.TextChoices):
    WISHLIST = "wishlist", "Wishlist"
    APPLIED = "applied", "Applied"
    SCREENING = "screening", "Screening"
    TECHNICAL = "technical", "Technical"
    HR_FINAL = "hr_final", "HR / Final"
    OFFER = "offer", "Offer"
    ACCEPTED = "accepted", "Accepted"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"
    GHOSTED = "ghosted", "Ghosted"


PIPELINE = [
    Status.WISHLIST.value, Status.APPLIED.value, Status.SCREENING.value,
    Status.TECHNICAL.value, Status.HR_FINAL.value, Status.OFFER.value,
    Status.ACCEPTED.value,
]
TERMINAL = frozenset({Status.REJECTED.value, Status.WITHDRAWN.value, Status.GHOSTED.value})
BOARD_COLUMNS = PIPELINE[:-1]
IN_PROGRESS = frozenset({
    Status.APPLIED.value, Status.SCREENING.value, Status.TECHNICAL.value,
    Status.HR_FINAL.value, Status.OFFER.value,
})


def rank(status):
    """Index of status in PIPELINE, or None for terminal/unknown statuses."""
    try:
        return PIPELINE.index(status)
    except ValueError:
        return None

CLOSED_COLUMNS = [
    Status.ACCEPTED.value, Status.REJECTED.value, Status.WITHDRAWN.value, Status.GHOSTED.value,
]
