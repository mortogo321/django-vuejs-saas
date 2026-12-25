from django.contrib import admin
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from accounts.views import SessionView, UsersView
from teams.views import (
    InviteCodeView,
    JoinView,
    MemberView,
    SwitchView,
    TeamDetailsView,
    TeamsView,
)

from .views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/session/", SessionView.as_view()),
    path("api/users/", UsersView.as_view()),
    path("api/teams/", TeamsView.as_view()),
    path("api/teams/join/", JoinView.as_view()),
    path("api/teams/<uuid:team_id>/", TeamDetailsView.as_view()),
    path("api/teams/<uuid:team_id>/switch/", SwitchView.as_view()),
    path("api/teams/<uuid:team_id>/invite-code/", InviteCodeView.as_view()),
    path("api/teams/<uuid:team_id>/members/<uuid:member_id>/", MemberView.as_view()),
]
