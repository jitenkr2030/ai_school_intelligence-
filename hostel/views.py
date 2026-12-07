"""Hostel views."""
from django.shortcuts import render, get_object_or_404
from users.decorators import module_required
from .models import Hostel, HostelRoom, HostelBedAllocation, HostelAttendance, HostelLeave, HostelVisitor, HostelComplaint, MessMenu


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    hostels = Hostel.objects.filter(school=school)
    total_capacity = sum(h.capacity for h in hostels)
    total_occupied = HostelBedAllocation.objects.filter(room__hostel__school=school, is_active=True).count()
    pending_leaves = HostelLeave.objects.filter(student__school=school, status="pending").count()
    open_complaints = HostelComplaint.objects.filter(student__school=school, status__in=["open","in_progress"]).count()
    return render(request, "hostel/home.html", {
        "hostels": hostels, "total_capacity": total_capacity, "total_occupied": total_occupied,
        "pending_leaves": pending_leaves, "open_complaints": open_complaints,
        "recent_complaints": HostelComplaint.objects.filter(student__school=school).order_by("-created_at")[:10],
        "recent_visitors": HostelVisitor.objects.filter(student__school=school).order_by("-visit_date")[:10],
        "recent_leaves": HostelLeave.objects.filter(student__school=school).order_by("-created_at")[:10],
    })


@module_required("dashboard")
def hostel_detail(request, pk):
    school = _school(request)
    hostel = get_object_or_404(Hostel, pk=pk, school=school)
    rooms = hostel.rooms.all()
    mess = MessMenu.objects.filter(hostel=hostel).order_by("-date")[:7]
    return render(request, "hostel/detail.html", {"hostel": hostel, "rooms": rooms, "mess": mess})
