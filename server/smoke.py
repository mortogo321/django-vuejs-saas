"""Uses the running stack through its public address, like a browser: make smoke"""

import json
import os
import re
import secrets
import subprocess
from http.cookiejar import CookieJar
from urllib.parse import urlencode
from urllib.request import HTTPCookieProcessor, Request, build_opener

import pytest

SITE = "http://localhost:8080"


class Browser:
    def __init__(self):
        self.cookies = CookieJar()
        self.opener = build_opener(HTTPCookieProcessor(self.cookies))

    def open(self, path, data=None, **options):
        request = Request(SITE + path, data, **options)
        # Browsers send this header, and Django compares it with the host
        request.add_header("Origin", SITE)
        return self.opener.open(request)

    def api(self, method, path, data=None):
        """The same as in frontend/src/api.ts"""
        token = {cookie.name: cookie.value for cookie in self.cookies}.get("csrftoken", "")
        headers = {"Content-Type": "application/json", "X-CSRFToken": token}
        body = data and json.dumps(data).encode()
        answer = self.open(f"/api/{path}", body, method=method, headers=headers).read()
        return json.loads(answer) if answer else None


@pytest.fixture
def browser():
    return Browser()


def manage(*args, **env):
    names = [f"--env={name}" for name in env]
    command = ["docker", "compose", "exec", "-T", *names, "backend", "python", "manage.py", *args]
    subprocess.run(command, env=os.environ | env, check=True)


@pytest.fixture
def names():
    """Names for two temporary users. Their teams are deleted with them."""
    names = [f"smoke-{secrets.token_hex(4)}" for _ in range(2)]
    yield names
    manage(
        "shell",
        "-c",
        f"""
from accounts.models import User
from teams.models import Team
users = User.objects.filter(username__in={names})
Team.objects.filter(memberships__user__in=users).delete()
users.delete()
""",
    )


def test_page_and_its_script(browser):
    page = browser.open("/")
    assert "default-src 'self'" in page.headers["Content-Security-Policy"]
    script = re.search(r'src="(/assets/[^"]+\.js)"', page.read().decode())[1]
    assert "javascript" in browser.open(script).headers["Content-Type"]


def test_two_people_share_a_team(names):
    ada, grace = Browser(), Browser()
    for person, name in zip([ada, grace], names, strict=True):
        assert person.api("GET", "session/") == {"username": ""}
        account = {"username": name, "password": secrets.token_urlsafe()}
        assert person.api("POST", "users/", account) == {"username": name}

    team = "teams/{id}/".format(**ada.api("POST", "teams/", {"name": "Smoke"}))
    invite_code = ada.api("GET", team)["invite_code"]
    grace.api("POST", "teams/join/", {"invite_code": invite_code})
    members = grace.api("GET", team)["members"]
    assert [member["username"] for member in members] == names

    ada.api("DELETE", f"{team}members/{members[1]['id']}/")
    assert grace.api("GET", "teams/") == []


def test_documentation_and_its_script(browser):
    page = browser.open("/api/docs/").read().decode()
    script = re.search(r'src="(/static/[^"]+swagger-ui-bundle[^"]+\.js)"', page)[1]
    assert "javascript" in browser.open(script).headers["Content-Type"]


def test_admin_login(browser, names):
    password = secrets.token_urlsafe()
    manage(
        "createsuperuser",
        "--noinput",
        f"--username={names[0]}",
        "--email=smoke@example.com",
        DJANGO_SUPERUSER_PASSWORD=password,
    )
    page = browser.open("/admin").read().decode()
    style = re.search(r'href="(/static/admin/css/base[^"]+)"', page)[1]
    assert "css" in browser.open(style).headers["Content-Type"]

    form = {
        "username": names[0],
        "password": password,
        "csrfmiddlewaretoken": re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)[1],
        "next": "/admin/teams/team/",
    }
    teams = browser.open("/admin/login/", urlencode(form).encode()).read().decode()
    assert "Select team to change" in teams
