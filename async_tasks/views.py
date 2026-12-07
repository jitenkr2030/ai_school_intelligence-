"""Async tasks views."""
from django.shortcuts import render
from users.decorators import module_required
from .models import RegisteredTask, TaskRun, ScheduledJob


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    tasks = RegisteredTask.objects.all()
    recent_runs = TaskRun.objects.filter(school=school).order_by("-created_at")[:50]
    schedules = ScheduledJob.objects.filter(school=school)
    return render(request, "async_tasks/home.html", {
        "tasks": tasks, "recent_runs": recent_runs, "schedules": schedules,
    })
