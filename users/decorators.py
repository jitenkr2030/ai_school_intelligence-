"""Role-based access decorators and helpers."""
from functools import wraps
from django.shortcuts import redirect, render
from django.http import HttpResponseForbidden
from .models import DEFAULT_ROLE_ACCESS


def module_required(module_code):
    """View decorator: only allow users whose role grants the module."""
    def decorator(view):
        @wraps(view)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect("/login/?next=" + request.path)
            if user.is_super_admin:
                return view(request, *args, **kwargs)
            access = DEFAULT_ROLE_ACCESS.get(user.role, set())
            if module_code not in access:
                return _forbidden(request, module_code)
            return view(request, *args, **kwargs)
        return _wrapped
    return decorator


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return redirect("/login/?next=" + request.path)
            if user.is_super_admin or user.role in roles:
                return view(request, *args, **kwargs)
            return _forbidden(request, ", ".join(roles))
        return _wrapped
    return decorator


def _forbidden(request, module_code):
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return HttpResponseForbidden("Access denied")
    return render(request, "403.html", {"module_code": module_code}, status=403)
