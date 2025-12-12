from django.conf import settings
from django.db import models

from posts.models import Comment, Post

User = settings.AUTH_USER_MODEL


class Notification(models.Model):
    NOTIF_TYPE_CHOICES = [
        ("like", "Like"),
        ("comment", "Comment"),
    ]
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    actor = models.ForeignKey(User, on_delete=models.CASCADE, related_name="actions")
    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True)
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, null=True, blank=True)
    notif_type = models.CharField(max_length=16, choices=NOTIF_TYPE_CHOICES)
    read = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-timestamp"]
