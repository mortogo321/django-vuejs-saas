import pytest

from conftest import ApiClient

from . import backends, views
from .models import User

PASSWORD = "correct horse battery staple"

pytestmark = pytest.mark.django_db


@pytest.fixture
def ada():
    return User.objects.create_user("ada", password=PASSWORD)


def log_in(client, username="ada", password=PASSWORD, **options):
    data = {"username": username, "password": password}
    return client.post("/api/session/", data, **options)


def sign_up(client, username="ada", password=PASSWORD, **options):
    data = {"username": username, "password": password}
    return client.post("/api/users/", data, **options)


def session(client):
    return client.get("/api/session/").json()


def test_sign_up_logs_in(client):
    response = sign_up(client)
    assert response.status_code == 201
    assert response.json() == {"username": "ada"}
    assert session(client) == {"username": "ada"}


def test_password_is_stored_as_an_argon2_hash(client):
    sign_up(client)
    assert User.objects.get().password.startswith("argon2$argon2id$")


@pytest.mark.parametrize(
    ("username", "password", "field"),
    [
        ("ADA", PASSWORD, "username"),
        ("аda", PASSWORD, "username"),  # noqa: RUF001 (a Cyrillic letter)
        ("grace", "short", "non_field_errors"),
        ("grace", "12345678901", "non_field_errors"),
        ("grace.hopper", "grace.hopper1", "non_field_errors"),
    ],
)
def test_sign_up_refuses_taken_names_and_weak_passwords(client, ada, username, password, field):
    response = sign_up(client, username, password)
    assert response.status_code == 400
    assert list(response.json()) == [field]
    assert User.objects.count() == 1
    assert session(client) == {"username": ""}


def test_log_in_and_out(client, ada):
    assert session(client) == {"username": ""}
    assert log_in(client).json() == {"username": "ada"}
    assert session(client) == {"username": "ada"}
    assert client.delete("/api/session/").status_code == 204
    assert session(client) == {"username": ""}


def test_wrong_password_and_unknown_name_look_the_same(client, ada):
    wrong_password = log_in(client, password="guess")
    unknown_name = log_in(client, username="grace")
    assert wrong_password.status_code == unknown_name.status_code == 403
    assert wrong_password.json() == unknown_name.json()
    assert session(client) == {"username": ""}


def test_locked_user_cannot_log_in(client, ada):
    User.objects.update(is_active=False)
    assert log_in(client).status_code == 403


@pytest.mark.parametrize("request_with_data", [log_in, sign_up])
def test_visitors_need_the_csrf_token(request_with_data):
    browser = ApiClient(enforce_csrf_checks=True)
    session(browser)
    assert "CSRF" in request_with_data(browser).json()["detail"]

    token = browser.cookies["csrftoken"].value
    response = request_with_data(browser, headers={"X-CSRFToken": token})
    assert "CSRF" not in str(response.json())


def test_only_json_is_accepted(client, ada):
    assert log_in(client, format="multipart").status_code == 415


def test_guessing_the_password_of_one_user_is_limited(client, ada, monkeypatch):
    monkeypatch.setattr(backends, "TRIES_PER_NAME", 2)
    User.objects.create_user("grace", password=PASSWORD)
    for _ in range(2):
        log_in(client, password="guess")
    assert log_in(client).status_code == 403
    assert log_in(client, "grace").status_code == 200


def test_the_login_page_of_the_admin_has_the_same_limit(client, monkeypatch, settings):
    settings.DEBUG = True  # The page then needs no collected static files
    monkeypatch.setattr(backends, "TRIES_PER_NAME", 1)
    User.objects.create_superuser("root", password=PASSWORD)
    form = {"username": "root", "password": PASSWORD}
    assert client.post("/admin/login/", form, format="multipart").status_code == 302
    response = ApiClient().post("/admin/login/", form, format="multipart")
    assert "Please enter the correct username and password" in response.content.decode()


def test_guessing_from_one_address_is_limited(client, ada, monkeypatch):
    monkeypatch.setattr(backends, "TRIES_PER_ADDRESS", 2)
    for number in range(2):
        # A visitor can send this header too, but nginx adds the real address at the end
        log_in(client, f"user{number}", headers={"X-Forwarded-For": f"10.0.0.{number}, 192.0.2.1"})
    assert log_in(client, headers={"X-Forwarded-For": "192.0.2.1"}).status_code == 403
    assert log_in(client, headers={"X-Forwarded-For": "192.0.2.2"}).status_code == 200


def test_creating_accounts_is_limited(client, monkeypatch):
    monkeypatch.setattr(views, "SIGN_UPS_PER_ADDRESS", 2)
    for _ in range(2):
        sign_up(client, password="short")
    assert sign_up(client).status_code == 429
    assert sign_up(client, headers={"X-Forwarded-For": "192.0.2.2"}).status_code == 201
