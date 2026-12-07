"""Transport app — buses, routes, drivers, trips."""
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from students.models import Student
from .models import Bus, Driver, Route, RouteStop, StudentRouteAllocation, Trip, Maintenance


def _school(request):
    return getattr(request, "school", None)


@module_required("transport")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    today = timezone.localdate()
    buses = Bus.objects.filter(school=school)
    routes = Route.objects.filter(school=school)
    today_trips = Trip.objects.filter(route__school=school, trip_date=today)
    return render(request, "transport/home.html", {
        "buses": buses, "routes": routes, "today_trips": today_trips, "today": today,
        "drivers": Driver.objects.filter(school=school, is_active=True),
    })


@module_required("transport")
def bus_list(request):
    school = _school(request)
    buses = Bus.objects.filter(school=school)
    return render(request, "transport/bus_list.html", {"buses": buses})


@module_required("transport")
def route_list(request):
    school = _school(request)
    routes = Route.objects.filter(school=school)
    return render(request, "transport/route_list.html", {"routes": routes})


@module_required("transport")
def route_detail(request, pk):
    school = _school(request)
    route = get_object_or_404(Route, pk=pk, school=school)
    stops = route.stops.order_by("order")
    allocations = route.allocations.filter(is_active=True).select_related("student")
    return render(request, "transport/route_detail.html", {
        "route": route, "stops": stops, "allocations": allocations,
    })


@module_required("transport")
def trip_create(request):
    school = _school(request)
    if request.method == "POST":
        from datetime import datetime
        route_id = request.POST.get("route")
        route = Route.objects.filter(pk=route_id, school=school).first()
        if route:
            trip_date = request.POST.get("trip_date") or timezone.localdate()
            direction = request.POST.get("direction", "pickup")
            Trip.objects.create(route=route, direction=direction, trip_date=trip_date, status="scheduled")
            messages.success(request, "Trip scheduled.")
        return redirect("transport:home")
    routes = Route.objects.filter(school=school, is_active=True)
    return render(request, "transport/trip_form.html", {"routes": routes, "direction_choices": Trip.Direction.choices})
