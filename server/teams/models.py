import secrets
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Team(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    name = models.CharField(max_length=100)
    # Everybody who knows it can join
    invite_code = models.CharField(max_length=100, unique=True, default=secrets.token_urlsafe)

    def __str__(self) -> str:
        return self.name

    @property
    def members(self) -> models.QuerySet:
        """The memberships with their users, in the order in which they joined."""
        return self.memberships.select_related("user").order_by("id")

    def change_invite_code(self) -> None:
        self.invite_code = secrets.token_urlsafe()
        self.save(update_fields=["invite_code"])


class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER = "owner"
        MEMBER = "member"

    # These ids grow with the time, so they also sort the members by when they joined
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    team = models.ForeignKey(Team, models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name="memberships")
    role = models.CharField(max_length=10, choices=Role, default=Role.MEMBER)
    # The active team of a user is the one with the newest time
    used_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["team", "user"], name="membership_once_per_team"),
            models.UniqueConstraint(
                fields=["team"], condition=models.Q(role="owner"), name="membership_one_owner"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user} in {self.team}"

    @property
    def is_owner(self) -> bool:
        return self.role == self.Role.OWNER
