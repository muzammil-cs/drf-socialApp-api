from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from notifications.tasks import send_comment_notification, send_like_notification

from .models import Comment, Like, Post
from .permissions import IsAuthorOrReadOnly
from .serializers import CommentSerializer, PostSerializer


@extend_schema(
    request={
        "multipart/form-data": {
            "type": "object",
            "properties": {"content": {"type": "string"}, "media": {"type": "string", "format": "binary"}},
            "required": ["content"],
        }
    }
)
class PostViewSet(viewsets.ModelViewSet):
    queryset = Post.objects.all().select_related("author").prefetch_related("comments", "likes")
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    arser_classes = [MultiPartParser, FormParser]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["author__username"]
    search_fields = ["content"]
    ordering_fields = ["created_at", "updated_at"]
    ordering = ["-created_at"]

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def like(self, request, pk=None):
        post = self.get_object()
        like, created = Like.objects.get_or_create(post=post, user=request.user)
        if created and request.user != post.author:
            print(f"Triggering notification for post {post.id} to user {post.author.id}")
            send_like_notification.delay(post.author.id, request.user.id, post.id)
        return Response({"detail": "Post liked." if created else "Already liked"}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAuthenticated])
    def unlike(self, request, pk=None):
        post = self.get_object()
        deleted, _ = Like.objects.filter(post=post, user=request.user).delete()
        if deleted:
            return Response({"detail": "Post unliked."}, status=status.HTTP_200_OK)
        return Response({"detail": "You hadn’t liked this post."}, status=status.HTTP_200_OK)


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]

    def get_queryset(self):
        post_id = self.kwargs.get("post_pk")
        return Comment.objects.filter(post_id=post_id).select_related("author", "post")

    def perform_create(self, serializer):
        post_id = self.kwargs.get("post_pk")
        comment = serializer.save(author=self.request.user, post_id=post_id)
        if comment.post.author != self.request.user:
            send_comment_notification.delay(comment.post.author.id, self.request.user.id, post_id, comment.id)


class FeedView(generics.ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        following_users = user.profile.following.all()
        following_user_ids = [p.user.id for p in following_users]
        return (
            Post.objects.filter(Q(author__id__in=following_user_ids) | Q(author=user))
            .select_related("author")
            .prefetch_related("comments", "likes")
            .order_by("-created_at")
        )
