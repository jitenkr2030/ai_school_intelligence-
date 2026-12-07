"""Documents views."""
from django.shortcuts import render, redirect
from django.utils import timezone
from django.db.models import Count
from django.contrib import messages
from users.decorators import module_required
from .models import Document, DocumentCategory


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    docs = Document.objects.filter(school=school).order_by("-created_at")
    today = timezone.localdate()
    upcoming_expiries = docs.filter(expires_on__gte=today, expires_on__lte=today + __import__("datetime").timedelta(days=30))
    expired = docs.filter(expires_on__lt=today, is_active=True)
    cat_counts = docs.values("category").annotate(c=Count("id"))
    cat_map = {c["category"]: c["c"] for c in cat_counts}
    return render(request, "documents/home.html", {
        "docs": docs[:100],
        "total": docs.count(),
        "expiring_soon": upcoming_expiries,
        "expired": expired,
        "cat_map": cat_map,
        "category_choices": DocumentCategory.choices,
        "today": today,
    })


@module_required("dashboard")
def upload(request):
    school = _school(request)
    if request.method == "POST":
        Document.objects.create(
            school=school,
            category=request.POST.get("category", "circular"),
            title=request.POST.get("title"),
            description=request.POST.get("description", ""),
            version=request.POST.get("version", "1.0"),
            expires_on=request.POST.get("expires_on") or None,
            uploaded_by=request.user,
        )
        messages.success(request, "Document registered.")
    return redirect("documents:home")
