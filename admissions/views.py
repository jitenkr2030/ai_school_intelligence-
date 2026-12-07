"""Admissions CRM — enquiries, leads, followups."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from students.models import Class
from tenants.models import AcademicYear
from .models import Enquiry, Followup, AdmissionTest


def _school(request):
    return getattr(request, "school", None)


@module_required("admissions")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    enquiries = Enquiry.objects.filter(school=school)
    statuses = enquiries.values("status").annotate(c=Count("id"))
    status_counts = {s["status"]: s["c"] for s in statuses}
    return render(request, "admissions/home.html", {
        "enquiries": enquiries.order_by("-created_at")[:30],
        "total": enquiries.count(),
        "status_counts": status_counts,
    })


@module_required("admissions")
def enquiry_create(request):
    school = _school(request)
    classes = Class.objects.filter(school=school)
    if request.method == "POST":
        ay = AcademicYear.objects.filter(school=school, is_current=True).first()
        Enquiry.objects.create(
            school=school,
            student_first_name=request.POST.get("student_first_name"),
            student_last_name=request.POST.get("student_last_name", ""),
            parent_name=request.POST.get("parent_name"),
            parent_phone=request.POST.get("parent_phone"),
            parent_email=request.POST.get("parent_email", ""),
            class_applying_id=request.POST.get("class_applying") or None,
            academic_year=ay,
            source=request.POST.get("source", "website"),
            status="new",
            notes=request.POST.get("notes", ""),
            assigned_to=request.user if request.user.role == "admission_manager" else None,
        )
        messages.success(request, "Enquiry captured.")
        return redirect("admissions:home")
    return render(request, "admissions/enquiry_form.html", {
        "classes": classes,
        "source_choices": Enquiry.Source.choices,
    })


@module_required("admissions")
def enquiry_detail(request, pk):
    school = _school(request)
    enquiry = get_object_or_404(Enquiry, pk=pk, school=school)
    followups = enquiry.followups.order_by("-date")
    if request.method == "POST":
        # Add followup or update status
        action = request.POST.get("action")
        if action == "followup":
            Followup.objects.create(
                enquiry=enquiry,
                mode=request.POST.get("mode", "call"),
                notes=request.POST.get("notes"),
                outcome=request.POST.get("outcome", ""),
                done_by=request.user,
            )
            enquiry.status = "follow_up"
            enquiry.save()
            messages.success(request, "Followup logged.")
        elif action == "status":
            enquiry.status = request.POST.get("status")
            if enquiry.status == "lost":
                enquiry.lost_reason = request.POST.get("lost_reason", "")
            enquiry.save()
            messages.success(request, f"Status updated to {enquiry.get_status_display()}.")
        return redirect("admissions:enquiry_detail", pk=enquiry.pk)
    return render(request, "admissions/enquiry_detail.html", {
        "enquiry": enquiry,
        "followups": followups,
        "status_choices": Enquiry.Status.choices,
        "mode_choices": Followup.Mode.choices,
    })
