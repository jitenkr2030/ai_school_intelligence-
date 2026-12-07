"""GPS tracking views."""
from django.shortcuts import render
from django.utils import timezone
from users.decorators import module_required
from transport.models import Bus, Route, Trip
from .models import BusGPSPosition, RouteDeviationAlert, BoardingEvent, ParentPickupConfirmation


def _school(request):
    return getattr(request, "school", None)


@module_required("transport")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    buses = Bus.objects.filter(school=school, is_active=True)
    today = timezone.localdate()
    today_trips = Trip.objects.filter(route__school=school, trip_date=today)
    # Latest position per bus
    bus_positions = []
    for b in buses:
        pos = b.gps_positions.order_by("-recorded_at").first()
        bus_positions.append({"bus": b, "position": pos})
    deviations = RouteDeviationAlert.objects.filter(bus__school=school, is_resolved=False).order_by("-created_at")[:10]
    boarding_today_all = BoardingEvent.objects.filter(bus__school=school, timestamp__date=today).order_by("-timestamp")
    boarding_today = boarding_today_all[:30]
    unverified = boarding_today_all.filter(is_verified=False).count()
    return render(request, "gps_tracking/home.html", {
        "bus_positions": bus_positions, "today_trips": today_trips,
        "deviations": deviations, "boarding_today": boarding_today, "unverified": unverified,
    })


@module_required("transport")
def bus_track(request, pk):
    from django.shortcuts import get_object_or_404
    school = _school(request)
    bus = get_object_or_404(Bus, pk=pk, school=school)
    positions = bus.gps_positions.order_by("-recorded_at")[:200]
    return render(request, "gps_tracking/bus_track.html", {"bus": bus, "positions": positions})


@module_required("transport")
def boarding(request):
    school = _school(request)
    events = BoardingEvent.objects.filter(bus__school=school).order_by("-timestamp")[:200]
    return render(request, "gps_tracking/boarding.html", {"events": events})


@module_required("transport")
def deviations(request):
    school = _school(request)
    items = RouteDeviationAlert.objects.filter(bus__school=school).order_by("-created_at")[:100]
    return render(request, "gps_tracking/deviations.html", {"items": items})
