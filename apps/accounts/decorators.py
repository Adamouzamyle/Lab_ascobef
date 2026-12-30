from functools import wraps
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def module_required(*codes):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not any(request.user.can_access(c) for c in codes):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator