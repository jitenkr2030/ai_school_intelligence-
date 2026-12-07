"""Middleware that attaches the current tenant (school) and role context to the request."""
from .models import School, User


class TenantMiddleware:
    """Resolve the active school from the logged-in user and attach to request.

    For SaaS Super Admin (no school), request.school is None and they can switch tenants
    via ?school=<id>.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.school = None
        request.is_super_admin = False
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            if user.is_super_admin:
                request.is_super_admin = True
                switch_id = request.GET.get("school") or request.session.get("super_admin_school_id")
                if switch_id:
                    try:
                        request.school = School.objects.get(pk=switch_id)
                        request.session["super_admin_school_id"] = switch_id
                    except School.DoesNotExist:
                        request.school = None
            else:
                request.school = user.school
        return self.get_response(request)


class RoleContextMiddleware:
    """Lightweight role flags for templates."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user and user.is_authenticated:
            request.role = user.role
        else:
            request.role = None
        return self.get_response(request)
