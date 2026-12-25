from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed, Throttled
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .limits import address_of, too_many
from .models import User
from .serializers import LoginSerializer, SessionSerializer, SignUpSerializer

# In one minute, and also when the name or the password is refused
SIGN_UPS_PER_ADDRESS = 10


class VisitorView(APIView):
    """An endpoint for visitors too.

    REST framework checks the CSRF token only of users who are logged in. Without this check,
    another website could log a visitor in to an account of its own.
    """

    permission_classes = [AllowAny]

    def initial(self, request: Request, *args, **kwargs) -> None:
        super().initial(request, *args, **kwargs)
        SessionAuthentication().enforce_csrf(request)


class SessionView(VisitorView):
    @extend_schema(responses=SessionSerializer)
    def get(self, request: Request) -> Response:
        """Shows who is logged in.

        The answer also sets the cookie with the CSRF token, which all other methods than GET need.
        """
        get_token(request)
        return Response(SessionSerializer(request.user).data)

    @extend_schema(request=LoginSerializer, responses=SessionSerializer)
    def post(self, request: Request) -> Response:
        """Logs in."""
        form = LoginSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        user = authenticate(request, **form.validated_data)
        if not user:
            raise AuthenticationFailed(
                "Wrong user name or password, or too many tries in the last minute."
            )
        login(request, user)
        return Response(SessionSerializer(user).data)

    @extend_schema(responses={204: None})
    def delete(self, request: Request) -> Response:
        """Logs out."""
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UsersView(VisitorView):
    @extend_schema(request=SignUpSerializer, responses={201: SessionSerializer})
    def post(self, request: Request) -> Response:
        """Creates an account and logs in."""
        if too_many(f"sign-up from {address_of(request)}", SIGN_UPS_PER_ADDRESS):
            raise Throttled(detail="Too many new accounts from your address. Wait a minute.")
        form = SignUpSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        user = User.objects.create_user(**form.validated_data)
        login(request, user)
        return Response(SessionSerializer(user).data, status=status.HTTP_201_CREATED)
