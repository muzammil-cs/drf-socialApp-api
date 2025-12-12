from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    EmailChangeConfirmView,
    EmailChangeRequestView,
    FollowToggleView,
    LogoutView,
    PasswordChangeView,
    ProfileUpdateView,
    RegisterView,
    UserDetailView,
)

app_name = "users"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", TokenObtainPairView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("me/", UserDetailView.as_view(), name="me"),
    path("me/follow/<str:username>", FollowToggleView.as_view(), name="follow_toggle"),
    path("me/profile/", ProfileUpdateView.as_view(), name="me_profile"),
    path("me/change-password/", PasswordChangeView.as_view(), name="change_password"),
    path("me/email-change/request/", EmailChangeRequestView.as_view(), name="email_change_request"),
    path("me/email-change/confirm/", EmailChangeConfirmView.as_view(), name="email_change_confirm"),
    path("me/logout", LogoutView.as_view(), name="logout"),
]
