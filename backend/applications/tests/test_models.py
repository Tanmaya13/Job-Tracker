import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from applications.models import Application, Company, HuntSettings, Interview, Offer, Reminder
from applications.status import BOARD_COLUMNS, PIPELINE, Status, rank
from applications.tests.factories import make_app, make_user
from jobtracker.scoping import owned_by


def test_pipeline_order():
    assert PIPELINE == ["wishlist", "applied", "screening", "technical", "hr_final", "offer", "accepted"]
    assert BOARD_COLUMNS == PIPELINE[:-1]
    assert rank("screening") == 2 and rank("ghosted") is None


@pytest.mark.django_db
def test_hunt_settings_load_is_per_user():
    a, b = make_user("a@example.com"), make_user("b@example.com")
    first = HuntSettings.load(a)
    assert HuntSettings.load(a).pk == first.pk and first.notice_period_days == 90
    assert HuntSettings.load(b).pk != first.pk


@pytest.mark.django_db
def test_notice_period_must_be_at_least_one_day():
    with pytest.raises(ValidationError):
        HuntSettings(owner=make_user(), notice_period_days=0).full_clean()


@pytest.mark.django_db
def test_company_names_are_unique_per_owner_not_globally():
    a, b = make_user("a@example.com"), make_user("b@example.com")
    Company.objects.create(owner=a, name="ACME Test Ltd")
    Company.objects.create(owner=b, name="ACME Test Ltd")
    with pytest.raises(IntegrityError), transaction.atomic():
        Company.objects.create(owner=a, name="ACME Test Ltd")


@pytest.mark.django_db
def test_find_or_create_matches_case_insensitively_within_owner():
    a, b = make_user("a@example.com"), make_user("b@example.com")
    c = Company.find_or_create(a, "Acme Cloud")
    assert Company.find_or_create(a, "  acme cloud ") == c
    other = Company.find_or_create(b, "acme cloud")
    assert other != c and other.owner == b and Company.objects.count() == 2


@pytest.mark.django_db
def test_rows_without_owner_are_invisible_to_every_user():
    Application.objects.create(company=Company.objects.create(name="Old v1"), role_title="Dev")
    staff = make_user("staff@example.com")
    staff.is_staff = staff.is_superuser = True
    staff.save()
    assert Application.objects.count() == 1
    assert owned_by(Application.objects.all(), staff).count() == 0
    assert owned_by(Application.objects.all(), make_user()).count() == 0


@pytest.mark.django_db
def test_renamed_audit_columns_exist():
    app = make_app()
    assert app.created_on and app.modified_on
    reminder = Reminder.objects.create(owner=app.owner, title="Call", due_at=app.created_on)
    assert reminder.created_on


@pytest.mark.django_db
def test_application_defaults_and_protect():
    app = make_app()
    assert app.status == Status.APPLIED and app.priority == "med"
    with pytest.raises(ProtectedError):
        app.company.delete()


@pytest.mark.django_db
def test_offer_total_ctc_treats_blank_as_zero():
    app = make_app()
    offer = Offer.objects.create(application=app, fixed_ctc=Decimal("24.00"), variable=None, joining_bonus=Decimal("2.50"))
    assert offer.total_ctc == Decimal("26.50")


@pytest.mark.django_db
def test_interview_self_rating_validated_1_to_5():
    app = make_app()
    for bad in (0, 6):
        with pytest.raises(ValidationError):
            Interview(application=app, round_name="R1", scheduled_at="2026-12-01T10:00:00+05:30", self_rating=bad).full_clean()
    for ok in (1, 5, None):
        Interview(application=app, round_name="R1", scheduled_at="2026-12-01T10:00:00+05:30", self_rating=ok).full_clean()
