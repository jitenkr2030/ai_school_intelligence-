from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class AIQuery(models.Model):
    """Logs of the AI Principal Assistant queries and responses."""

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_queries")
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_queries")
    question = models.TextField()
    intent = models.CharField(max_length=100, blank=True, help_text="Detected question intent")
    response = models.TextField()
    sources = models.JSONField(default=list, help_text="List of source records referenced")
    reporting_period = models.CharField(max_length=100, blank=True)
    is_estimate = models.BooleanField(default=False, help_text="Whether any figures are estimates")
    calculation = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]


class AIInsight(models.Model):
    """Pre-computed insights surfaced by the predictive analytics layer."""

    class InsightType(models.TextChoices):
        ATTENDANCE_RISK = "attendance_risk", "Attendance Risk"
        ACADEMIC_DECLINE = "academic_decline", "Academic Decline"
        FEE_DEFAULTER = "fee_defaulter", "Fee Defaulter Risk"
        STAFFING_GAP = "staffing_gap", "Staffing Gap"
        ADMISSSION_FORECAST = "admission_forecast", "Admission Forecast"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="ai_insights")
    insight_type = models.CharField(max_length=30, choices=InsightType.choices)
    title = models.CharField(max_length=200)
    description = models.TextField()
    severity = models.CharField(max_length=15, choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")], default="medium")
    affected_records = models.JSONField(default=list, help_text="References to affected students/classes/etc.")
    recommendation = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    resolved_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
