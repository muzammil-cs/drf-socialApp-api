import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "socialApp.settings")

app = Celery("socialApp")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
