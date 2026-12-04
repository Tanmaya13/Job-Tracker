import pytest
from django.test import override_settings

pytestmark = pytest.mark.django_db

INDEX = "<html><body>built app</body></html>"


@pytest.fixture
def built_app(tmp_path):
    (tmp_path / "index.html").write_text(INDEX)
    with override_settings(FRONTEND_DIST=tmp_path):
        yield tmp_path


def test_client_route_serves_index_html(client, built_app):
    response = client.get("/board")
    assert response.status_code == 200
    assert INDEX in response.content.decode()
    assert response["Cache-Control"] == "no-cache"


def test_unknown_api_route_is_not_swallowed(client, built_app):
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert INDEX not in response.content.decode()


def test_admin_and_allauth_routes_are_not_swallowed(client, built_app):
    admin = client.get("/admin/login/")
    assert admin.status_code == 200
    assert INDEX not in admin.content.decode()
    allauth = client.get("/_allauth/browser/v1/config")
    assert allauth.status_code == 200
    assert allauth.json()["status"] == 200


def test_missing_build_answers_404_with_hint(client, tmp_path):
    with override_settings(FRONTEND_DIST=tmp_path):  # an empty folder: no index.html
        response = client.get("/board")
    assert response.status_code == 404
    assert 'Run "npm run build" in frontend/.' in response.content.decode()
