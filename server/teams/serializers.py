from rest_framework import serializers

from .models import Membership, Team


class NewTeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ["name"]


class JoinSerializer(serializers.Serializer):
    invite_code = serializers.CharField()


class TeamSerializer(serializers.ModelSerializer):
    """A team, and the role that the user has in it."""

    id = serializers.UUIDField(source="team.id")
    name = serializers.CharField(source="team.name")

    class Meta:
        model = Membership
        fields = ["id", "name", "role"]
        read_only_fields = ["role"]


class MemberSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")

    class Meta:
        model = Membership
        fields = ["id", "username", "role"]
        read_only_fields = ["role"]


class TeamDetailsSerializer(TeamSerializer):
    invite_code = serializers.SerializerMethodField()
    members = MemberSerializer(source="team.members", many=True)

    class Meta(TeamSerializer.Meta):
        fields = [*TeamSerializer.Meta.fields, "invite_code", "members"]

    def get_invite_code(self, membership: Membership) -> str | None:
        """Only the owner can see it."""
        return membership.team.invite_code if membership.is_owner else None
