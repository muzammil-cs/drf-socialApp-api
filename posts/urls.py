from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CommentViewSet, FeedView, PostViewSet

app_name = "posts"

router = DefaultRouter()
router.register("posts", PostViewSet, basename="posts")

comment_list = CommentViewSet.as_view(
    {
        "get": "list",
        "post": "create",
    }
)

urlpatterns = [
    path("", include(router.urls)),
    path("posts/<int:post_pk>/comments/", comment_list, name="post-comments"),
    path("feed/", FeedView.as_view(), name="feed"),
]
