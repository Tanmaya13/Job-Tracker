from django.shortcuts import render
from django.utils import timezone

from applications.models import Offer

URGENT_DAYS = 3


def _deadline_state(deadline, today):
    if deadline is None:
        return ""
    days = (deadline - today).days
    if days < 0:
        return "past"
    return "urgent" if days <= URGENT_DAYS else ""


def offer_compare(request):
    today = timezone.localdate()
    offers = list(Offer.objects.select_related("application__company"))
    for offer in offers:
        offer.deadline_state = _deadline_state(offer.decision_deadline, today)
    best = max(offers, key=lambda o: o.total_ctc, default=None)
    return render(
        request,
        "applications/offer_compare.html",
        {"offers": offers, "best_offer_id": best.pk if best and best.total_ctc else None},
    )
