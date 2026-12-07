"""Compliance views."""
from django.shortcuts import render
from django.utils import timezone
from users.decorators import module_required
from .models import ComplianceRecord, ComplianceCalendarItem, Committee, Meeting, Inspection


def _school(request):
    return getattr(request, "school", None)


@module_required("documents")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    today = timezone.localdate()
    records = ComplianceRecord.objects.filter(school=school)
    upcoming = ComplianceCalendarItem.objects.filter(school=school, due_date__gte=today, status__in=["pending","in_progress"]).order_by("due_date")[:20]
    overdue = ComplianceCalendarItem.objects.filter(school=school, due_date__lt=today, status__in=["pending","in_progress"])
    expiring = records.filter(valid_until__gte=today, valid_until__lte=today + __import__("datetime").timedelta(days=60))
    return render(request, "compliance/home.html", {
        "records": records, "upcoming": upcoming, "overdue": overdue, "expiring": expiring,
        "committees": Committee.objects.filter(school=school),
        "inspections": Inspection.objects.filter(school=school).order_by("-conducted_on")[:10],
    })


@module_required("documents")
def calendar(request):
    school = _school(request)
    items = ComplianceCalendarItem.objects.filter(school=school).order_by("due_date")
    return render(request, "compliance/calendar.html", {"items": items})
