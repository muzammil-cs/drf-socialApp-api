from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail


User = get_user_model()


@shared_task(bind=True, max_retries=3)
def send_like_notification(self, recipient_id, actor_id, post_id):
    try:
        recipient = User.objects.get(id=recipient_id)
        actor = User.objects.get(id=actor_id)
        subject = f"{actor.username} liked your post"
        message = f"Hi {recipient.username}, {actor.username} liked your post: /posts/{post_id}/"
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient.email])
    except Exception as e:
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3)
def send_comment_notification(self, recipient_id, actor_id, post_id, comment_id):
    try:
        recipient = User.objects.get(id=recipient_id)
        actor = User.objects.get(id=actor_id)
        subject = f"{actor.username} commented on your post"
        message = (
            f"Hi {recipient.username}, {actor.username} commented on your post: /posts/{post_id}/#comment-{comment_id}"
        )
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient.email])
    except Exception as e:
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3)
def send_follow_notification(self, recipient_id, actor_id):
    try:
        recipient = User.objects.get(pk=recipient_id)
        actor = User.objects.get(pk=actor_id)
        subject = f"{actor.username} started following you"
        message = f"Hi {recipient.username}, {actor.username} started following you"
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [recipient.email])
    except Exception as e:
        raise self.retry(exc=e)
