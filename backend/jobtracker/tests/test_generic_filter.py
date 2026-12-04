import warnings

import pytest
from rest_framework import serializers
from rest_framework.test import APIRequestFactory, force_authenticate

from applications.models import Company
from jobtracker.constants import INVALID_PAGE_MESSAGE, MAX_PAGE_SIZE, PAGE_NOT_FOUND_MESSAGE
from jobtracker.generic_filter import GenericFilterApi
from jobtracker.scoping import owned_by

pytestmark = pytest.mark.django_db


class CompanyFilterSerializer(serializers.Serializer):
    # No min_value on page/page_size: the view itself must answer 400 for bad paging.
    page = serializers.IntegerField(required=False)
    page_size = serializers.IntegerField(required=False)
    order_by = serializers.CharField(required=False)
    order_type = serializers.CharField(required=False)
    name = serializers.CharField(required=False)
    id = serializers.ListField(child=serializers.IntegerField(), required=False)


class CompanyReadSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class CompanyListApi(GenericFilterApi):
    serializer_class = CompanyFilterSerializer
    read_serializer_class = CompanyReadSerializer
    model = Company

    def get_queryset(self):
        return owned_by(Company.objects.all(), self.request.user)


class UnorderedCompanyListApi(CompanyListApi):
    def get_queryset(self):
        return super().get_queryset().order_by()


def call(user, body, view=CompanyListApi):
    request = APIRequestFactory().post("/test/list", body, format="json")
    force_authenticate(request, user=user)
    return view.as_view()(request)


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("a@example.com", "a@example.com")


def make_companies(user, *names):
    return [Company.objects.create(owner=user, name=n) for n in names]


def test_text_filter_is_contains_and_list_filter_is_in(user):
    acme, globex, _ = make_companies(user, "ACME Test Ltd", "Globex", "Initech")
    assert [r["name"] for r in call(user, {"name": "acme"}).data["results"]] == ["ACME Test Ltd"]
    response = call(user, {"id": [acme.id, globex.id], "order_by": "name"})
    assert response.data["count"] == 2


def test_order_by_known_field_and_unknown_field_falls_back(user):
    make_companies(user, "B Co", "A Co", "C Co")
    asc = call(user, {"order_by": "name", "order_type": "asc"}).data["results"]
    desc = call(user, {"order_by": "name", "order_type": "desc"}).data["results"]
    assert [r["name"] for r in asc] == ["A Co", "B Co", "C Co"]
    assert [r["name"] for r in desc] == ["C Co", "B Co", "A Co"]
    unknown = call(user, {"order_by": "password; drop"})
    assert unknown.status_code == 200 and unknown.data["count"] == 3


def test_page_past_the_end_is_400_with_message(user):
    make_companies(user, "A Co")
    response = call(user, {"page": 2})
    assert response.status_code == 400
    assert response.data == {"message": PAGE_NOT_FOUND_MESSAGE, "error": PAGE_NOT_FOUND_MESSAGE}


def test_huge_page_size_is_capped(user):
    Company.objects.bulk_create(
        [Company(owner=user, name=f"Co {i}") for i in range(MAX_PAGE_SIZE + 5)])
    response = call(user, {"page_size": 100000})
    assert response.status_code == 200
    assert response.data["count"] == MAX_PAGE_SIZE + 5
    assert len(response.data["results"]) == MAX_PAGE_SIZE


@pytest.mark.parametrize("body", [{"page": 0}, {"page_size": 0}, {"page": -1}])
def test_page_zero_is_400(user, body):
    response = call(user, body)
    assert response.status_code == 400
    assert response.data["message"] == INVALID_PAGE_MESSAGE


def test_unordered_queryset_gets_stable_default_order(user):
    first, second, third = make_companies(user, "A Co", "B Co", "C Co")
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # UnorderedObjectListWarning would fail the test
        response = call(user, {}, view=UnorderedCompanyListApi)
    assert [r["id"] for r in response.data["results"]] == [third.id, second.id, first.id]


def test_equal_sort_values_page_without_repeats(user):
    # Every company has the same (blank) notes, so only the id tie-breaker keeps the pages apart.
    make_companies(user, "A Co", "B Co", "C Co", "D Co", "E Co")
    seen = []
    for page in (1, 2, 3):
        seen += [r["id"] for r in call(user, {"order_by": "notes", "page_size": 2, "page": page}).data["results"]]
    assert len(seen) == len(set(seen)) == 5
    desc = call(user, {"order_by": "notes", "order_type": "desc"}).data["results"]
    assert [r["id"] for r in desc] == sorted((r["id"] for r in desc), reverse=True)
