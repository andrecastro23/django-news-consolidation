from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import ApiToken


def role_required(*roles):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if request.user.profile.role not in roles:
                messages.error(request, "You do not have permission for this page.")
                return redirect("article-list")
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


def token_user(request):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Token "):
        return None
    key = header.split(" ", 1)[1].strip()
    token = ApiToken.objects.select_related("user__profile").filter(key=key).first()
    if token is None:
        return None
    return token.user


def user_has_role(user, *roles):
    return bool(user and hasattr(user, "profile") and user.profile.role in roles)
