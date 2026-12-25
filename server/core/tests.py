import os
import secrets
import subprocess
import sys
from uuid import uuid4

import pytest
from django.conf import settings
from django.core.management import call_command
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory


def check(*options, **env):
    """Runs "manage.py check" in a new process, because the settings are read only once."""
    return subprocess.run(
        [sys.executable, "manage.py", "check", *options],
        cwd=settings.BASE_DIR,
        env=os.environ | env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_health(client):
    response = client.get("/api/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_works_without_https(client, settings):
    settings.SECURE_SSL_REDIRECT = True
    assert client.get("/api/health/").status_code == 200
    assert client.get("/admin/").status_code == 301


def test_api_documentation_is_complete():
    call_command("spectacular", validate=True, fail_on_warn=True, file=os.devnull)


def test_visitors_can_use_only_three_endpoints(client, endpoints):
    public = {"/api/health/", "/api/session/", "/api/users/"}
    others = [(method, path) for method, path in endpoints if path not in public]
    assert len(others) >= 7
    for method, path in others:
        url = path.format(team_id=uuid4(), member_id=uuid4())
        assert client.generic(method, url).status_code == 403, (method, path)


def test_new_endpoint_needs_a_login():
    @api_view()
    def endpoint(request):
        return Response()

    assert endpoint(APIRequestFactory().get("/")).status_code == 403


def test_admin_needs_a_login(client):
    response = client.get("/admin/")
    assert response.status_code == 302
    assert response.url.startswith("/admin/login/")


def test_other_hosts_are_refused(client):
    assert client.get("/api/health/", headers={"host": "example.com"}).status_code == 400


def test_public_site_needs_its_own_secret_key():
    result = check(ALLOWED_HOSTS="example.com", DJANGO_SECRET_KEY="")
    assert result.returncode != 0
    assert "set DJANGO_SECRET_KEY too" in result.stderr


def test_public_site_has_no_security_warnings():
    result = check(
        "--deploy",
        "--fail-level=WARNING",
        ALLOWED_HOSTS="example.com",
        DJANGO_SECRET_KEY=secrets.token_hex(32),
        USE_HTTPS="True",
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.django_db
def test_migrations_match_the_models():
    call_command("makemigrations", check=True, dry_run=True)
