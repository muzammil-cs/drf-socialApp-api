from django.contrib.sessions.models import Session
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from .models import AuditLog


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR")
    return ip


def revoke_user_token(user):
    try:
        tokens = OutstandingToken.objects.filter(user=user)
        for t in tokens:
            BlacklistedToken.objects.get_or_create(token=t)
    except Exception:
        pass


def kill_user_sessions(user):
    try:
        sessions = Session.objects.all()
        for s in sessions:
            data = s.get_decoded()
            if str(data.get("_auth_user_id")) == user.pk:
                s.delete()
    except Exception:
        pass


def create_audit(user, action, request=None, extra=None):
    ip = get_client_ip(request) if request is not None else None
    user_agent = request.META.get("HTTP_USER_AGENT") if request is not None else None
    AuditLog.objects.create(user=user, action=action, ip_address=ip, user_agent=user_agent, extra=extra or {})
