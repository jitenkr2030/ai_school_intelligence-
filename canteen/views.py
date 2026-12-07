"""Canteen views."""
from django.shortcuts import render
from users.decorators import module_required
from .models import CanteenVendor, MenuItem, DailyMenu, MealSubscription, CanteenSale, FoodWastageRecord, FoodComplaint


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    from django.db.models import Sum
    from django.utils import timezone
    today = timezone.localdate()
    sales_today = CanteenSale.objects.filter(school=school, date=today).aggregate(t=Sum("amount"))["t"] or 0
    wastage_avg = FoodWastageRecord.objects.filter(school=school).count()
    return render(request, "canteen/home.html", {
        "vendors": CanteenVendor.objects.filter(school=school),
        "menu_items": MenuItem.objects.filter(school=school),
        "subscriptions": MealSubscription.objects.filter(school=school, is_active=True),
        "sales_today": sales_today,
        "wastage_records": FoodWastageRecord.objects.filter(school=school).order_by("-date")[:10],
        "complaints": FoodComplaint.objects.filter(school=school).order_by("-date")[:10],
    })


@module_required("dashboard")
def sales(request):
    school = _school(request)
    sales = CanteenSale.objects.filter(school=school).order_by("-date")[:200]
    return render(request, "canteen/sales.html", {"sales": sales})


@module_required("dashboard")
def wastage(request):
    school = _school(request)
    records = FoodWastageRecord.objects.filter(school=school).order_by("-date")
    return render(request, "canteen/wastage.html", {"records": records})
