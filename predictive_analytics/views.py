"""Predictive analytics views — forecasts, scenarios, anomalies, benchmarks, summaries."""
from django.shortcuts import render, redirect
from django.db.models import Sum, Count
from django.utils import timezone
from django.contrib import messages
from decimal import Decimal
from users.decorators import module_required
from .models import Forecast, WhatIfScenario, Anomaly, Benchmark, ManagementSummary
from tenants.models import Branch
from students.models import Student
from fees.models import FeeInvoice, FeePayment, Expense


def _school(request):
    return getattr(request, "school", None)


@module_required("ai_assistant")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    forecasts = Forecast.objects.filter(school=school).order_by("-generated_at")[:20]
    scenarios = WhatIfScenario.objects.filter(school=school).order_by("-created_at")[:10]
    anomalies = Anomaly.objects.filter(school=school, is_resolved=False).order_by("-detected_at")[:20]
    benchmarks = Benchmark.objects.filter(school=school).order_by("-created_at")[:20]
    summaries = ManagementSummary.objects.filter(school=school)[:5]
    return render(request, "predictive_analytics/home.html", {
        "forecasts": forecasts, "scenarios": scenarios,
        "anomalies": anomalies, "benchmarks": benchmarks,
        "summaries": summaries,
    })


@module_required("ai_assistant")
def forecasts(request):
    school = _school(request)
    items = Forecast.objects.filter(school=school).order_by("-generated_at")
    return render(request, "predictive_analytics/forecasts.html", {"forecasts": items})


@module_required("ai_assistant")
def run_forecast(request):
    """Generate a simple linear-trend forecast for fee collection next month."""
    school = _school(request)
    if request.method != "POST":
        return redirect("predictive_analytics:home")
    today = timezone.localdate()
    past_payments = []
    for i in range(3, 0, -1):
        d = today.replace(day=1) - __import__("datetime").timedelta(days=1)
        d = d.replace(day=1) - __import__("datetime").timedelta(days=(i-1)*31)
        amt = FeePayment.objects.filter(invoice__school=school, payment_date__month=d.month, payment_date__year=d.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
        past_payments.append(amt)
    avg = sum(past_payments) / max(len(past_payments), 1) if past_payments else Decimal(0)
    next_month = today.replace(day=1) + __import__("datetime").timedelta(days=32)
    next_month = next_month.replace(day=1)
    Forecast.objects.create(
        school=school, metric="fee_collection", period_label=next_month.strftime("%Y-%m"),
        forecast_value=avg, lower_bound=avg*Decimal("0.85"), upper_bound=avg*Decimal("1.15"),
        confidence_pct=Decimal("65.00"),
        historical_basis=f"Average of last 3 months ({past_payments})",
        methodology="moving_average_3month",
        assumptions="Assumes no major fee schedule changes; 65% confidence interval ±15%.",
        is_estimate=True,
    )
    messages.success(request, f"Fee collection forecast for {next_month.strftime('%B %Y')}: ₹{avg:,.0f}")
    return redirect("predictive_analytics:forecasts")


@module_required("ai_assistant")
def scenarios(request):
    school = _school(request)
    items = WhatIfScenario.objects.filter(school=school).order_by("-created_at")
    return render(request, "predictive_analytics/scenarios.html", {"scenarios": items})


@module_required("ai_assistant")
def run_scenario(request):
    """What-if: enrollment change → revenue/expenses/surplus simulation."""
    school = _school(request)
    if request.method != "POST":
        return redirect("predictive_analytics:scenarios")
    name = request.POST.get("name", "Untitled scenario")
    change_pct = Decimal(request.POST.get("change_pct", "0"))
    current_students = Student.objects.filter(school=school, status="active").count()
    new_count = int(current_students * (1 + change_pct/100))
    today = timezone.localdate()
    avg_collection = FeePayment.objects.filter(invoice__school=school, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    avg_per_student = (avg_collection / current_students) if current_students else Decimal(0)
    projected_revenue = avg_per_student * new_count
    expenses = Expense.objects.filter(school=school, date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    # Assume variable cost ~30% per new student
    projected_expenses = expenses + (avg_per_student * Decimal("0.30") * (new_count - current_students))
    surplus = projected_revenue - projected_expenses
    WhatIfScenario.objects.create(
        school=school, name=name,
        description=f"If enrollment changes by {change_pct}%: {current_students} → {new_count} students.",
        parameter_changes={"enrollment_change_pct": str(change_pct), "current_students": current_students, "projected_students": new_count},
        projected_revenue=projected_revenue, projected_expenses=projected_expenses, projected_surplus=surplus,
        created_by=request.user,
    )
    messages.success(request, f"Scenario '{name}' simulated: projected surplus ₹{surplus:,.0f}")
    return redirect("predictive_analytics:scenarios")


@module_required("ai_assistant")
def anomalies(request):
    school = _school(request)
    items = Anomaly.objects.filter(school=school).order_by("-detected_at")
    return render(request, "predictive_analytics/anomalies.html", {"anomalies": items})


@module_required("ai_assistant")
def benchmarks(request):
    school = _school(request)
    items = Benchmark.objects.filter(school=school).order_by("-created_at")
    return render(request, "predictive_analytics/benchmarks.html", {"benchmarks": items})
