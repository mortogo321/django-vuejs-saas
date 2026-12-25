from uuid import UUID

from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User

from .models import Membership, Team
from .serializers import (
    JoinSerializer,
    NewTeamSerializer,
    TeamDetailsSerializer,
    TeamSerializer,
)

# The API returns these lists in one piece, so they must not grow without an end.
# Requests at the same time can go over a limit by a few, which does no harm.
MAX_TEAMS = 20
MAX_MEMBERS = 100


def add_member(team: Team, user: User, role: Membership.Role) -> Membership:
    """Makes the team the active one too. For a member, that is the only change."""
    if user.memberships.exclude(team=team).count() >= MAX_TEAMS:
        raise PermissionDenied(f"You cannot be in more than {MAX_TEAMS} teams.")
    if team.memberships.exclude(user=user).count() >= MAX_MEMBERS:
        raise PermissionDenied(f"The team is full. It has {MAX_MEMBERS} members.")
    membership, _ = Membership.objects.update_or_create(
        team=team,
        user=user,
        defaults={"used_at": timezone.now()},
        create_defaults={"role": role},
    )
    return membership


class TeamsView(APIView):
    @extend_schema(responses=TeamSerializer(many=True))
    def get(self, request: Request) -> Response:
        """Lists the teams of the user. The first one is the active team."""
        memberships = request.user.memberships.select_related("team").order_by("-used_at")
        return Response(TeamSerializer(memberships, many=True).data)

    @extend_schema(request=NewTeamSerializer, responses={201: TeamSerializer})
    @transaction.atomic
    def post(self, request: Request) -> Response:
        """Creates a team that belongs to the user, and makes it the active team."""
        form = NewTeamSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        membership = add_member(form.save(), request.user, Membership.Role.OWNER)
        return Response(TeamSerializer(membership).data, status=status.HTTP_201_CREATED)


class JoinView(APIView):
    @extend_schema(request=JoinSerializer, responses=TeamSerializer)
    def post(self, request: Request) -> Response:
        """Adds the user to the team with this invite code, and makes it the active team."""
        form = JoinSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        team = Team.objects.filter(invite_code=form.validated_data["invite_code"]).first()
        if not team:
            raise NotFound("This invite link does not work. Ask the team owner for a new one.")
        membership = add_member(team, request.user, Membership.Role.MEMBER)
        return Response(TeamSerializer(membership).data)


class TeamView(APIView):
    """An endpoint of one team.

    Users who are not in the team get a 404 before the method runs. The answer is the same when
    there is no such team, so nobody can find out which teams exist.
    """

    def initial(self, request: Request, *args, **kwargs) -> None:
        super().initial(request, *args, **kwargs)
        memberships = request.user.memberships.select_related("team")
        self.membership = memberships.filter(team=kwargs["team_id"]).first()
        if not self.membership:
            raise NotFound("You are not in this team.")
        self.team = self.membership.team


class TeamDetailsView(TeamView):
    @extend_schema(responses=TeamDetailsSerializer)
    def get(self, request: Request, team_id: UUID) -> Response:
        """Shows the members, and to the owner also the invite code."""
        return Response(TeamDetailsSerializer(self.membership).data)


class SwitchView(TeamView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request, team_id: UUID) -> Response:
        """Makes this the active team."""
        self.membership.used_at = timezone.now()
        self.membership.save(update_fields=["used_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class InviteCodeView(TeamView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request: Request, team_id: UUID) -> Response:
        """Changes the invite code, so that the old one stops working. Only for the owner."""
        if not self.membership.is_owner:
            raise PermissionDenied("Only the owner can change the invite link.")
        self.team.change_invite_code()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MemberView(TeamView):
    @extend_schema(responses={204: None})
    @transaction.atomic
    def delete(self, request: Request, team_id: UUID, member_id: UUID) -> Response:
        """Removes a member. The owner can remove all others, and members can only leave."""
        member = get_object_or_404(self.team.memberships, id=member_id)
        if member != self.membership and not self.membership.is_owner:
            raise PermissionDenied("Only the owner can remove other members.")
        if member.is_owner:
            raise PermissionDenied("The owner cannot leave the team.")
        member.delete()
        if self.membership.is_owner:
            # Otherwise the removed person could come back with the old one
            self.team.change_invite_code()
        return Response(status=status.HTTP_204_NO_CONTENT)
