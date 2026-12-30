from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from .models import LoginEvent


def _ip(request):
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR") or None


@receiver(user_logged_in)
def on_login(sender, request, user, **kwargs):
    LoginEvent.objects.create(user=user, username=user.get_username(), event="LOGIN", ip=_ip(request))


@receiver(user_logged_out)
def on_logout(sender, request, user, **kwargs):
    if user is not None:
        LoginEvent.objects.create(user=user, username=user.get_username(), event="LOGOUT", ip=_ip(request))


@receiver(user_login_failed)
def on_failed(sender, credentials, request=None, **kwargs):
    LoginEvent.objects.create(username=str(credentials.get("username", ""))[:150], event="ECHEC", ip=_ip(request))