from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest

from .limits import address_of, too_many
from .models import User

# In one minute
TRIES_PER_NAME = 10
TRIES_PER_ADDRESS = 60


class LimitedBackend(ModelBackend):
    """Slows down people who guess passwords, on the login page of the admin too."""

    def authenticate(
        self, request: HttpRequest | None, username: str, password: str
    ) -> User | None:
        if too_many(f"login as {username}", TRIES_PER_NAME) or (
            request and too_many(f"login from {address_of(request)}", TRIES_PER_ADDRESS)
        ):
            # Django handles this like a wrong password
            raise PermissionDenied
        return super().authenticate(request, username, password)
