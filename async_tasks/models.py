"""Async tasks module — Celery task registry + scheduler view.

In a real production deploy with Celery + Redis + beat scheduler, this provides
a UI to view registered tasks, queued jobs, scheduled runs, and results.
For now we store the metadata; the actual celery worker is opt-in.
"""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class RegisteredTask(models.Model):
    """Registry of async tasks discoverable from the UI."""
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    category = models.CharField(
        max_length=30,
        choices=[
            ("notification","Notification"),
            ("sync","Data Sync"),
            ("report","Report Generation"),
            ("ai","AI / Predictive"),
            ("cleanup","Cleanup / Retention"),
            ("integration","Integration"),
            ("backup","Backup"),
            ("other","Other"),
        ],
        default="other",
    )
    default_schedule = models.CharField(max_length=50, blank=True, help_text="Cron expr or interval")
    is_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


class TaskRun(models.Model):
    """Log of every async task run — queue position, status, result."""
    task = models.ForeignKey(RegisteredTask, on_delete=models.SET_NULL, null=True, blank=True, related_name="runs")
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name="task_runs")
    triggered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(
        max_length=15,
        choices=[("queued","Queued"),("running","Running"),("succeeded","Succeeded"),("failed","Failed"),("cancelled","Cancelled")],
        default="queued",
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_sec = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    result_summary = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]


class ScheduledJob(models.Model):
    """Scheduled job (celery-beat equivalent)."""
    class Schedule(models.TextChoices):
        CRON = "cron", "Cron Expression"
        INTERVAL = "interval", "Fixed Interval"
        ONE_TIME = "one_time", "One Time"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="scheduled_jobs")
    task = models.ForeignKey(RegisteredTask, on_delete=models.CASCADE, related_name="schedules")
    name = models.CharField(max_length=200)
    schedule_type = models.CharField(max_length=15, choices=Schedule.choices, default=Schedule.CRON)
    cron_expr = models.CharField(max_length=50, blank=True)
    interval_sec = models.PositiveIntegerField(default=0)
    next_run_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    last_run_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
