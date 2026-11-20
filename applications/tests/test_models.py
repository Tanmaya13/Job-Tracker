import pytest
from decimal import Decimal
from django.db.models import ProtectedError
from applications.status import Status, PIPELINE, BOARD_COLUMNS, rank
from django.core.exceptions import ValidationError
from applications.models import HuntSettings, Company, Application, Interview, Offer


def test_pipeline_order():
    assert PIPELINE == ["wishlist", "applied", "screening", "technical", "hr_final", "offer", "accepted"]
    assert BOARD_COLUMNS == PIPELINE[:-1]
    assert rank("screening") == 2 and rank("ghosted") is None


@pytest.mark.django_db
def test_hunt_settings_singleton():
    a = HuntSettings.load()
    b = HuntSettings.load()
    assert a.pk == b.pk == 1 and a.notice_period_days == 90


@pytest.mark.django_db
def test_company_find_or_create_case_insensitive():
    c = Company.find_or_create("Acme Cloud")
    assert Company.find_or_create("  acme cloud ") == c and Company.objects.count() == 1


@pytest.mark.django_db
def test_application_defaults_and_protect():
    app = Application.objects.create(company=Company.find_or_create("Acme"), role_title="SDE-2")
    assert app.status == Status.APPLIED and app.priority == "med"
    with pytest.raises(ProtectedError):
        app.company.delete()


@pytest.mark.django_db
def test_offer_total_ctc_treats_blank_as_zero():
    app = Application.objects.create(company=Company.find_or_create("Acme"), role_title="SDE-2")
    offer = Offer.objects.create(application=app, fixed_ctc=Decimal("24.00"), variable=None, joining_bonus=Decimal("2.50"))
    assert offer.total_ctc == Decimal("26.50")


@pytest.mark.django_db
def test_interview_self_rating_validated_1_to_5():
    app = Application.objects.create(company=Company.find_or_create("Acme"), role_title="SDE-2")
    for bad in (0, 6):
        with pytest.raises(ValidationError):
            Interview(application=app, round_name="R1", scheduled_at="2026-12-01T10:00:00+05:30", self_rating=bad).full_clean()
    for ok in (1, 5, None):
        Interview(application=app, round_name="R1", scheduled_at="2026-12-01T10:00:00+05:30", self_rating=ok).full_clean()
