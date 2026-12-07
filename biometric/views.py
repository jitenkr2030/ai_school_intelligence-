"""Biometric views."""
from django.shortcuts import render
from users.decorators import module_required
from .models import BiometricDevice, BiometricLog, RFIDCard


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    devices = BiometricDevice.objects.filter(school=school)
    recent_logs_all = BiometricLog.objects.filter(device__school=school).order_by("-punch_time")
    recent_logs = recent_logs_all[:50]
    unmatched = recent_logs_all.filter(is_matched=False).count()
    cards = RFIDCard.objects.filter(school=school)
    return render(request, "biometric/home.html", {
        "devices": devices, "recent_logs": recent_logs,
        "unmatched": unmatched, "cards": cards,
    })


@module_required("dashboard")
def device_detail(request, pk):
    from django.shortcuts import get_object_or_404
    school = _school(request)
    device = get_object_or_404(BiometricDevice, pk=pk, school=school)
    logs = device.logs.order_by("-punch_time")[:200]
    enrollments = device.enrollments.all()
    return render(request, "biometric/device_detail.html", {"device": device, "logs": logs, "enrollments": enrollments})


@module_required("dashboard")
def logs(request):
    school = _school(request)
    logs = BiometricLog.objects.filter(device__school=school).order_by("-punch_time")[:500]
    return render(request, "biometric/logs.html", {"logs": logs})
