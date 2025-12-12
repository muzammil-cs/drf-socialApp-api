from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.urls import reverse
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken


from notifications.tasks import send_follow_notification

from .serializers import (
    EmailChangeConfirmSerializer,
    EmailChangeRequestSerializer,
    LogoutSerializer,
    PasswordChangeSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    UserSerializer,
)
from .utils import create_audit, kill_user_sessions, revoke_user_token

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer


class UserDetailView(generics.RetrieveAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class ProfileUpdateView(generics.RetrieveUpdateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ProfileUpdateSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_object(self):
        return self.request.user.profile

    @extend_schema(
        request={
            "multipart/form-data": {
                "type": "object",
                "properties": {"bio": {"type": "string"}, "avatar": {"type": "string", "format": "binary"}},
                "required": [],
            }
        }
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)


class PasswordChangeView(generics.GenericAPIView):
    serializer_class = PasswordChangeSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_Scoped = "password_change"

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        revoke_user_token(user)
        kill_user_sessions(user)

        create_audit(user=user, action="password_change", request=request, extra={"note": "Password changed via API"})

        return Response({"detail": "Password changed successfully."}, status=status.HTTP_200_OK)


class EmailChangeRequestView(generics.GenericAPIView):
    serializer_class = EmailChangeRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_Scoped = "email_change"

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        req = serializer.save()
        confirm_path = reverse("users:email_change_confirm")
        confirm_url = request.build_absolute_uri(f"{confirm_path}?token={req.token}")
        send_mail(
            subject="Confirm your new email",
            message=f"Click to confirm your new email: {confirm_url}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[req.new_email],
            fail_silently=False,
        )

        create_audit(
            user=request.user,
            action="email_change_request",
            request=request,
            extra={"new_email": req.new_email, "token": str(req.token)},
        )

        return Response({"detail": "Confirmation sent to new email."}, status=status.HTTP_200_OK)


class EmailChangeConfirmView(generics.GenericAPIView):
    serializer_class = EmailChangeConfirmSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        data = request.data.copy()
        if "token" not in data and "token" in request.query_params:
            data["token"] = request.query_params["token"]
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        revoke_user_token(user)
        kill_user_sessions(user)

        create_audit(
            user=user,
            action="email_change_confirmed",
            request=request,
            extra={"message": "email changed via confirmation link"},
        )

        return Response({"detail": "Email updated successfully."}, status=status.HTTP_200_OK)


class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = LogoutSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        refresh_token = serializer.validated_data["refresh"]

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            pass

        create_audit(user=request.user, action="logout", request=request, extra={})
        return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


class FollowToggleView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, username, *args, **kwargs):

        try:
            target_user = User.objects.get(username=username)
            target_profile = target_user.profile
        except User.DoesNotExist:
            return Response({"detail": "this username not exists"}, status=status.HTTP_404_NOT_FOUND)

        current_profile = request.user.profile
        if target_profile == current_profile:
            return Response({"detail": "You cant follow yourself"}, status=status.HTTP_400_BAD_REQUEST)

        if target_profile in current_profile.following.all():
            target_profile.followers.remove(current_profile)
            action_done = "unfollowed"

        else:
            target_profile.followers.add(current_profile)
            action_done = "followed"
            send_follow_notification.delay(target_user.id, current_profile.user.id)

        return Response(
            {
                "detail": f"Successfully {action_done} {target_user.username}",
                "target_user_followers_count": target_profile.followers.all().count(),
                "target_user_following_count": target_profile.following.all().count(),
                "current_user_followers_count": current_profile.followers.all().count(),
                "current_user_following_count": current_profile.following.all().count(),
            },
            status=status.HTTP_200_OK,
        )
