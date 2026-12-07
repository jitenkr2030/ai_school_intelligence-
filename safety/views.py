"""Safety & Incident Management app."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from .models import Camera, CameraAlert, Incident, EmergencyContact, SafetyCheck


def _school(request):
    return getattr(request, "school", None)


@module_required("safety")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    incidents = Incident.objects.filter(school=school).order_by("-incident_date")
    open_incidents = incidents.filter(status__in=["open", "investigating", "action_pending"])
    cameras = Camera.objects.filter(school=school)
    alerts = CameraAlert.objects.filter(camera__school=school).order_by("-timestamp")[:20]
    unreviewed = CameraAlert.objects.filter(camera__school=school, reviewed=False).count()
    return render(request, "safety/home.html", {
        "incidents": incidents[:20], "open_incidents": open_incidents,
        "cameras": cameras, "alerts": alerts, "unreviewed": unreviewed,
    })


@module_required("safety")
def incident_detail(request, pk):
    school = _school(request)
    incident = get_object_or_404(Incident, pk=pk, school=school)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "assign":
            incident.assigned_to_id = request.POST.get("assigned_to") or None
            incident.status = "investigating"
            incident.save()
            messages.success(request, "Incident reassigned.")
        elif action == "resolve":
            incident.corrective_action = request.POST.get("corrective_action", "")
            incident.resolution = request.POST.get("resolution", "")
            incident.status = "resolved"
            incident.closed_on = timezone.localdate()
            incident.save()
            messages.success(request, "Incident marked resolved.")
        elif action == "review_alert":
            alert_id = request.POST.get("alert_id")
            alert = CameraAlert.objects.filter(pk=alert_id, camera__school=school).first()
            if alert:
                alert.reviewed = True
                alert.reviewed_by = request.user
                alert.review_notes = request.POST.get("review_notes", "")
                alert.save()
                messages.success(request, "Alert reviewed.")
        return redirect("safety:incident_detail", pk=incident.pk)
    return render(request, "safety/incident_detail.html", {"incident": incident})


@module_required("safety")
def incident_create(request):
    school = _school(request)
    if request.method == "POST":
        Incident.objects.create(
            school=school,
            category=request.POST.get("category", "other"),
            severity=request.POST.get("severity", "low"),
            location=request.POST.get("location", ""),
            incident_date=request.POST.get("incident_date") or timezone.localdate(),
            incident_time=request.POST.get("incident_time") or None,
            description=request.POST.get("description", ""),
            evidence=request.POST.get("evidence", ""),
            assigned_to_id=request.POST.get("assigned_to") or None,
            status="open",
        )
        messages.success(request, "Incident registered.")
        return redirect("safety:home")
    return render(request, "safety/incident_form.html", {
        "category_choices": Incident.Category.choices,
        "severity_choices": Incident.Severity.choices,
    })
