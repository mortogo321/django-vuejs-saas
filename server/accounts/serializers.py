from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import ASCIIUsernameValidator
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import User


class SessionSerializer(serializers.Serializer):
    username = serializers.CharField(allow_blank=True, help_text="Empty for a visitor")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class SignUpSerializer(LoginSerializer):
    username = serializers.CharField(
        max_length=User._meta.get_field("username").max_length,
        validators=[
            # Letters of other alphabets can look the same, like the Latin and the Cyrillic a
            ASCIIUsernameValidator(),
            UniqueValidator(User.objects.all(), "This user name is taken.", lookup="iexact"),
        ],
    )

    def validate(self, attrs: dict) -> dict:
        validate_password(attrs["password"], User(username=attrs["username"]))
        return attrs
