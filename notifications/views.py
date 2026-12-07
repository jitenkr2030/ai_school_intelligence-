"""Notification & Automation views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from .models import NotificationTemplate, AutomationRule, Notification, ApprovalWorkflow


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    notifications = Notification.objects.filter(school=school).order_by("-sent_at")[:50]
    pending_approvals = ApprovalWorkflow.objects.filter(school=school, status="pending").order_by("-created_at")[:20]
    rules = AutomationRule.objects.filter(school=school)
    templates = NotificationTemplate.objects.filter(school=school)
    return render(request, "notifications/home.html", {
        "notifications": notifications,
        "pending_approvals": pending_approvals,
        "rules": rules, "templates": templates,
    })


@module_required("dashboard")
def approve(request, pk):
    school = _school(request)
    approval = get_object_or_404(ApprovalWorkflow, pk=pk, school=school)
    if request.method == "POST":
        decision = request.POST.get("decision")
        if decision in ("approved", "rejected"):
            approval.status = decision
            approval.decided_by = request.user
            approval.decided_on = timezone.now()
            approval.decision_notes = request.POST.get("notes", "")
            approval.save()
            messages.success(request, f"Approval {decision}.")
    return redirect("notifications:home")


@module_required("dashboard")
def rule_create(request):
    school = _school(request)
    if request.method == "POST":
        AutomationRule.objects.create(
            school=school,
            name=request.POST.get("name"),
            trigger=request.POST.get("trigger"),
            target=request.POST.get("target", "parent"),
            is_active=True,
        )
        messages.success(request, "Automation rule created.")
    return redirect("notifications:home")
