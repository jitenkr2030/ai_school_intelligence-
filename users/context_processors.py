"""Context processor exposing role access and common helpers to templates."""
from .models import DEFAULT_ROLE_ACCESS, MODULES


def user_role_context(request):
    user = getattr(request, "user", None)
    school = getattr(request, "school", None)
    ctx = {
        "MODULES": MODULES,
        "school": school,
        "is_super_admin": bool(getattr(request, "is_super_admin", False)),
    }
    if user and user.is_authenticated:
        access = set(DEFAULT_ROLE_ACCESS.get(user.role, []))
        if user.is_super_admin:
            access = {m for m, _ in MODULES}
        ctx.update({
            "user_role": user.role,
            "user_role_display": user.get_role_display() if hasattr(user, "get_role_display") else user.role,
            "user_role_access": access,
            "user_school": user.school,
            "user_display_name": user.display_name if hasattr(user, "display_name") else user.email,
        })
    else:
        ctx.update({
            "user_role": None,
            "user_role_access": set(),
        })
    return ctx
