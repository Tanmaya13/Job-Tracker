import pytest
from django.core.cache import cache

# Reuse the user and API client fixtures of the applications tests.
from applications.tests.conftest import api, other_user, user_a  # noqa: F401


@pytest.fixture(autouse=True)
def clear_rate_limits():
    """allauth keeps its rate limits (e.g. one verification mail per address per 3 minutes) in the
    cache; clear it so one test's sign-ups don't throttle the next test."""
    cache.clear()
    yield
    cache.clear()
