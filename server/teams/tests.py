from uuid import uuid4

import pytest
from django.db import IntegrityError

from . import views
from .models import Membership, Team


@pytest.fixture
def ada(new_user):
    """Owns the team Engines."""
    client = new_user("ada")
    client.post("/api/teams/", {"name": "Engines"})
    return client


@pytest.fixture
def grace(new_user, ada):
    """Is a member of the team of Ada."""
    client = new_user("grace")
    join(client, details(ada)["invite_code"])
    return client


def teams(client):
    return [team["name"] for team in client.get("/api/teams/").json()]


def details(client):
    """The active team."""
    active = client.get("/api/teams/").json()[0]
    return client.get(f"/api/teams/{active['id']}/").json()


def join(client, invite_code):
    return client.post("/api/teams/join/", {"invite_code": invite_code})


def members(client):
    return {member["username"]: member["role"] for member in details(client)["members"]}


def remove(client, username):
    team = details(client)
    [member] = [member for member in team["members"] if member["username"] == username]
    return client.delete(f"/api/teams/{team['id']}/members/{member['id']}/")


def test_creating_a_team_makes_you_the_owner(new_user):
    client = new_user("ada")
    assert teams(client) == []
    response = client.post("/api/teams/", {"name": "Engines"})
    assert response.status_code == 201
    assert client.get("/api/teams/").json() == [response.json()]
    assert members(client) == {"ada": "owner"}


def test_joining_with_the_invite_code(ada, new_user):
    grace = new_user("grace")
    response = join(grace, details(ada)["invite_code"])
    assert response.status_code == 200
    assert response.json()["role"] == "member"
    assert members(ada) == members(grace) == {"ada": "owner", "grace": "member"}


def test_wrong_invite_code(ada, new_user):
    grace = new_user("grace")
    assert join(grace, "guess").status_code == 404
    assert teams(grace) == []


def test_switching_and_joining_again_change_the_active_team(ada):
    engines = details(ada)
    ada.post("/api/teams/", {"name": "Looms"})
    assert teams(ada) == ["Looms", "Engines"]

    assert ada.post(f"/api/teams/{engines['id']}/switch/").status_code == 204
    assert teams(ada) == ["Engines", "Looms"]

    ada.post("/api/teams/", {"name": "Notes"})
    assert join(ada, engines["invite_code"]).json()["role"] == "owner"
    assert teams(ada) == ["Engines", "Notes", "Looms"]


def test_other_users_get_a_404_from_every_endpoint_of_a_team(ada, grace, new_user, endpoints):
    linus = new_user("linus")
    linus.post("/api/teams/", {"name": "Kernels"})
    before = details(ada)
    ids = {"team_id": before["id"], "member_id": before["members"][1]["id"]}

    checked = [(method, path) for method, path in endpoints if "{team_id}" in path]
    assert len(checked) >= 4
    for method, path in checked:
        response = linus.generic(method, path.format(**ids))
        assert response.status_code == 404, (method, path)
        # The same answer as for a team that does not exist
        unknown = linus.generic(method, path.format(**ids | {"team_id": uuid4()}))
        assert response.json() == unknown.json()
    assert details(ada) == before


def test_member_of_another_team_cannot_be_removed(ada, grace, new_user):
    linus = new_user("linus")
    linus.post("/api/teams/", {"name": "Kernels"})
    [_, member] = details(ada)["members"]
    url = f"/api/teams/{details(linus)['id']}/members/{member['id']}/"
    assert linus.delete(url).status_code == 404
    assert "grace" in members(ada)


def test_only_the_owner_sees_and_changes_the_invite_code(ada, grace):
    team = details(ada)
    assert details(grace)["invite_code"] is None
    assert grace.post(f"/api/teams/{team['id']}/invite-code/").status_code == 403
    assert details(ada)["invite_code"] == team["invite_code"]

    assert ada.post(f"/api/teams/{team['id']}/invite-code/").status_code == 204
    assert details(ada)["invite_code"] != team["invite_code"]


def test_members_can_leave_but_not_remove_others(ada, grace, new_user):
    join(new_user("linus"), details(ada)["invite_code"])
    assert remove(grace, "linus").status_code == 403
    assert remove(grace, "ada").status_code == 403
    assert remove(grace, "grace").status_code == 204
    assert members(ada) == {"ada": "owner", "linus": "member"}
    assert teams(grace) == []


def test_removed_member_cannot_come_back_with_the_old_link(ada, grace):
    old_code = details(ada)["invite_code"]
    assert remove(ada, "grace").status_code == 204
    assert join(grace, old_code).status_code == 404
    assert members(ada) == {"ada": "owner"}


def test_owner_cannot_leave(ada, grace):
    assert remove(ada, "ada").status_code == 403
    assert members(ada) == {"ada": "owner", "grace": "member"}


def test_number_of_members_is_limited(ada, grace, new_user, monkeypatch):
    monkeypatch.setattr(views, "MAX_MEMBERS", 2)
    invite_code = details(ada)["invite_code"]
    assert join(new_user("linus"), invite_code).status_code == 403
    assert join(grace, invite_code).status_code == 200


def test_number_of_teams_is_limited(ada, monkeypatch):
    monkeypatch.setattr(views, "MAX_TEAMS", 1)
    assert ada.post("/api/teams/", {"name": "Looms"}).status_code == 403
    assert Team.objects.count() == 1


def test_database_allows_one_owner_per_team(ada, grace):
    with pytest.raises(IntegrityError):
        Membership.objects.update(role=Membership.Role.OWNER)


def test_number_of_queries_does_not_grow_with_the_team(
    ada, grace, new_user, django_assert_num_queries
):
    team = details(ada)
    for name in ["linus", "margaret"]:
        join(new_user(name), team["invite_code"])
    # Session, user, membership with the team, members with their names
    with django_assert_num_queries(3):
        ada.get(f"/api/teams/{team['id']}/")
