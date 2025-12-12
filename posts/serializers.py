from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Comment, Like, Post

User = get_user_model()


class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.ReadOnlyField(source="author.username")

    class Meta:
        model = Comment
        fields = ["id", "author", "author_username", "content", "created_at"]
        read_only_fields = ["author", "author_username", "created_at"]


class LikeSerializer(serializers.ModelSerializer):
    user_username = serializers.ReadOnlyField(source="user.username")

    class Meta:
        model = Like
        fields = ["id", "user", "user_username", "created_at"]
        read_only_fields = ["user", "user_username", "created_at"]


class PostSerializer(serializers.ModelSerializer):
    author_username = serializers.ReadOnlyField(source="author.username")
    comments = CommentSerializer(many=True, read_only=True)
    likes_count = serializers.IntegerField(source="likes.count", read_only=True)
    liked_by_user = serializers.SerializerMethodField()
    media = serializers.FileField(required=False, allow_null=True, help_text="Upload an optional image/video")

    class Meta:
        model = Post
        fields = [
            "id",
            "author",
            "author_username",
            "content",
            "media",
            "created_at",
            "updated_at",
            "comments",
            "likes_count",
            "liked_by_user",
        ]
        read_only_fields = [
            "author",
            "author_username",
            "created_at",
            "updated_at",
            "comments",
            "likes_count",
            "liked_by_user",
        ]

        def validate_media(self, value):
            max_size = 50 * 1024 * 1024
            if value.size > max_size:
                raise serializers.ValidationError("File size cannot exceed 50MB")

            allowed_types = ["image/", "video/"]
            content_type = value.content_type
            if not any(content_type.startswith(t) for t in allowed_types):
                raise serializers.ValidationError("File must be an image or video")

            return value

        def create(self, validated_data):
            media = validated_data.pop("media", None)
            post = Post.objects.create(**validated_data)
            if media:
                post.media = media
                post.save()

            return post

    def get_liked_by_user(self, obj) -> bool:
        user = self.context["request"].user
        if user.is_authenticated:
            return obj.likes.filter(user=user).exists()
        return False
