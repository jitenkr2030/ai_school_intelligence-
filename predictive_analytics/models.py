"""AI Predictive Analytics & Decision Intelligence (section 28).

Trend analysis, forecasting, what-if simulations, scenario planning,
anomaly detection. Stores forecasts + scenarios + tracked anomalies.
"""
from django.db import models
from django.utils import timezone
from decimal import Decimal
from tenants.models import School
from users.models import User


class Forecast(models.Model):
    """A predicted metric for a future period — enrollment, fee collection, etc."""
    class Metric(models.TextChoices):
        ENROLLMENT = "enrollment", "Student Enrollment"
        FEE_COLLECTION = "fee_collection", "Fee Collection"
        OUTSTANDING_FEES = "outstanding_fees", "Outstanding Fees"
        ATTENDANCE = "attendance", "Attendance Rate"
        ADMISSIONS = "admissions", "Admission Count"
        STAFFING = "staffing", "Staffing Required"
        TRANSPORT_DELAY = "transport_delay", "Transport Delay"
        REVENUE = "revenue", "Revenue"
        EXPENSES = "expenses", "Expenses"
        MAINTENANCE = "maintenance", "Maintenance Issues"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="forecasts")
    metric = models.CharField(max_length=20, choices=Metric.choices, default=Metric.ENROLLMENT)
    period_label = models.CharField(max_length=50, help_text="e.g. 2026-12, FY27-Q1")
    forecast_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    lower_bound = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    upper_bound = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    confidence_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    historical_basis = models.TextField(blank=True, help_text="Historical data and period used")
    methodology = models.CharField(max_length=100, default="linear_trend", help_text="linear_trend/moving_avg/seasonal_arima/etc.")
    assumptions = models.TextField(blank=True)
    is_estimate = models.BooleanField(default=True)
    generated_at = models.DateTimeField(default=timezone.now)


class WhatIfScenario(models.Model):
    """User-defined simulation scenario (e.g. 'enrollment +15%')."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="what_if_scenarios")
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    parameter_changes = models.JSONField(default=dict, help_text="Map of parameter → change amount")
    projected_revenue = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    projected_expenses = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    projected_surplus = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class Anomaly(models.Model):
    """Detected anomaly in school operations."""
    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Domain(models.TextChoices):
        ATTENDANCE = "attendance", "Attendance"
        ACADEMICS = "academics", "Academics"
        FEES = "fees", "Fees"
        STAFF = "staff", "Staff"
        TRANSPORT = "transport", "Transport"
        SAFETY = "safety", "Safety"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="anomalies")
    domain = models.CharField(max_length=15, choices=Domain.choices, default=Domain.OTHER)
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.MEDIUM)
    description = models.TextField()
    detected_at = models.DateTimeField(default=timezone.now)
    metric_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    expected_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    deviation_pct = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    evidence = models.JSONField(default=dict, blank=True)
    is_resolved = models.BooleanField(default=False)
    resolution_notes = models.TextField(blank=True)


class Benchmark(models.Model):
    """Comparative benchmark across branches / schools."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="benchmarks")
    branch_label = models.CharField(max_length=100, help_text="Branch name or 'Group'")
    metric = models.CharField(max_length=50)
    value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    period_label = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class ManagementSummary(models.Model):
    """Auto-generated management summary — short natural-language digest."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="management_summaries")
    period_label = models.CharField(max_length=50)
    summary_text = models.TextField()
    key_highlights = models.JSONField(default=list, blank=True)
    concerns = models.JSONField(default=list, blank=True)
    recommendations = models.JSONField(default=list, blank=True)
    generated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-generated_at"]
