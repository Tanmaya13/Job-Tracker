"""Offer comparison rules."""
from datetime import timedelta

SOON_DAYS = 3


def deadline_state(deadline, today):
    """'past' before today, 'soon' within SOON_DAYS days, 'ok' later, None when there is no deadline."""
    if deadline is None:
        return None
    if deadline < today:
        return "past"
    if deadline <= today + timedelta(days=SOON_DAYS):
        return "soon"
    return "ok"


def best_offer_ids(offers):
    """Ids of the offers with the highest total CTC (ties all count); none when no offer has a total."""
    top = max((offer.total_ctc for offer in offers), default=0)
    if top <= 0:
        return set()
    return {offer.pk for offer in offers if offer.total_ctc == top}
