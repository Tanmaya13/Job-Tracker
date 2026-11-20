import re

import pytest

from applications.models import Reminder
from applications.tests.factories import aware

pytestmark = pytest.mark.django_db


def test_base_layout_has_rail_and_no_external_assets(client, owner):
    html = client.get("/").content.decode()
    for label in ["Dashboard", "Board", "List", "Contacts", "Offers", "Reminders", "My hunt"]:
        assert label in html
    assert not re.search(r'(src|href)="https?://', html)


def test_overdue_badge_count(client, owner):
    Reminder.objects.create(title="x", due_at=aware(2020, 1, 1))
    Reminder.objects.create(title="y", due_at=aware(2020, 1, 1), done=True)
    assert client.get("/").context["overdue_count"] == 1


def test_login_page_shows_only_google(client):
    html = client.get("/accounts/login/").content.decode()
    assert "Sign in with Google" in html and 'name="password"' not in html


def test_denied_page_links_to_sign_in(client):
    html = client.get("/accounts/denied/").content.decode()
    assert 'href="/accounts/login/"' in html
