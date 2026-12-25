from uuid import uuid4

import pytest
from rest_framework.test import APIClient

from accounts.models import User


class ApiClient(APIClient):
    default_format = "json"


@pytest.fixture(autouse=True)
def own_cache(settings):
    """Other keys in the same Redis keep each test apart from the site and from the other tests."""
    settings.CACHES = {"default": {**settings.CACHES["default"], "KEY_PREFIX": uuid4().hex}}


@pytest.fixture
def client():
    return ApiClient()


@pytest.fixture
def new_user(db):
    """Creates a user, and returns a client that is logged in."""

    def create(username):
        client = ApiClient()
        client.force_login(User.objects.create(username=username))
        return client

    return create


@pytest.fixture
def endpoints(client):
    """Method and path of every endpoint in the API documentation, new ones included."""
    paths = client.get("/api/schema/?format=json").json()["paths"]
    return [(method.upper(), path) for path, methods in paths.items() for method in methods]
