# users/serializers.py
from datetime import timedelta

from django.contrib.auth import get_user_model, password_validation
from django.utils import timezone
from rest_framework import serializers

from .models import EmailChangeRequest, Profile

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[password_validation.validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password", "password2")

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with that email already exists.")
        return value.lower()

    def validate(self, data):
        if data["password"] != data["password2"]:
            raise serializers.ValidationError({"password": "Passwords do not match."})
        return data

    def create(self, validated_data):
        validated_data.pop("password2")
        password = validated_data.pop("password")
        validated_data["email"] = validated_data["email"].lower()
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class ProfileSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True)

    class Meta:
        model = Profile
        fields = ("bio", "avatar", "followers")
        read_only_fields = ("followers",)


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ("id", "username", "email", "profile")


class ProfileUpdateSerializer(serializers.ModelSerializer):
    avatar = serializers.ImageField(required=False, allow_null=True, help_text="upload you avatar/image here")

    class Meta:
        model = Profile
        fields = ("bio", "avatar")


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[password_validation.validate_password])

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save()
        return user


class EmailChangeRequestSerializer(serializers.Serializer):
    new_email = serializers.EmailField()

    def validate_new_email(self, value):
        value = value.lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already in use.")
        return value

    def save(self, **kwargs):
        user = self.context["request"].user
        new_email = self.validated_data["new_email"].lower()
        req = EmailChangeRequest.objects.create(user=user, new_email=new_email)
        return req


class EmailChangeConfirmSerializer(serializers.Serializer):
    token = serializers.UUIDField()

    def validate_token(self, value):
        try:
            req = EmailChangeRequest.objects.get(token=value, used=False)
        except EmailChangeRequest.DoesNotExist:
            raise serializers.ValidationError("Invalid token.")
        if timezone.now() - req.created_at > timedelta(hours=24):
            raise serializers.ValidationError("Token expired.")
        return value

    def save(self, **kwargs):
        token = self.validated_data["token"]
        req = EmailChangeRequest.objects.get(token=token, used=False)
        user = req.user
        user.email = req.new_email
        user.save()
        req.used = True
        req.save()
        return user


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(write_only=True, help_text="Refresh token to blacklist")
