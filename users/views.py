"""Auth views — login, logout, profile."""
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST
from .models import LoginHistory


def login_view(request):
    if request.user.is_authenticated:
        return redirect("/")
    error = None
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        user = authenticate(request, username=email, password=password)
        if user is None:
            # Try case-insensitive email lookup
            from .models import User
            try:
                u = User.objects.get(email__iexact=email)
                if u.check_password(password):
                    user = u
            except User.DoesNotExist:
                user = None
        if user is None:
            error = "Invalid email or password."
            LoginHistory.objects.create(user=None, ip_address=_ip(request), success=False)
        elif not user.is_active:
            error = "Account disabled."
        else:
            login(request, user)
            LoginHistory.objects.create(user=user, ip_address=_ip(request), success=True, user_agent=request.META.get("HTTP_USER_AGENT", "")[:500])
            nxt = request.GET.get("next") or "/"
            return redirect(nxt)
    return render(request, "login.html", {"error": error})


@require_POST
@login_required
def logout_view(request):
    logout(request)
    return redirect("/login/")


def _ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


@login_required
def profile_view(request):
    return render(request, "users/profile.html", {})
