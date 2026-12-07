"""Payroll app — salary structures, payslips."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal
from django.contrib import messages
from users.decorators import module_required
from staff.models import Employee
from .models import SalaryStructure, Payslip, PayrollRun


def _school(request):
    return getattr(request, "school", None)


@module_required("payroll")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    today = timezone.localdate()
    payslips = Payslip.objects.filter(school=school, month=today.month, year=today.year)
    gross_month = payslips.aggregate(t=Sum("basic")+Sum("hra")+Sum("da")+Sum("transport_allowance")+Sum("medical_allowance")+Sum("special_allowance"))["t"] or Decimal(0)
    net_month = sum(p.net for p in payslips)
    runs = PayrollRun.objects.filter(school=school).order_by("-year", "-month")
    return render(request, "payroll/home.html", {
        "payslips": payslips,
        "gross_month": gross_month,
        "net_month": net_month,
        "runs": runs,
        "month": today.month, "year": today.year,
    })


@module_required("payroll")
def payslip_list(request):
    school = _school(request)
    payslips = Payslip.objects.filter(school=school).order_by("-year", "-month", "employee__first_name")
    return render(request, "payroll/payslip_list.html", {"payslips": payslips})


@module_required("payroll")
def payslip_detail(request, pk):
    school = _school(request)
    payslip = get_object_or_404(Payslip, pk=pk, school=school)
    return render(request, "payroll/payslip_detail.html", {"p": payslip})


@module_required("payroll")
def run_payroll(request):
    """Generate payslips for all active employees for current month."""
    school = _school(request)
    if request.method != "POST":
        return redirect("payroll:home")
    today = timezone.localdate()
    if PayrollRun.objects.filter(school=school, month=today.month, year=today.year).exists():
        messages.warning(request, f"Payroll for {today.month}/{today.year} already processed.")
        return redirect("payroll:home")
    employees = Employee.objects.filter(school=school, status="active")
    count = 0
    for emp in employees:
        ss = getattr(emp, "salary_structure", None)
        if not ss:
            continue
        Payslip.objects.create(
            school=school, employee=emp, month=today.month, year=today.year,
            basic=ss.basic, hra=ss.hra, da=ss.da,
            transport_allowance=ss.transport_allowance, medical_allowance=ss.medical_allowance, special_allowance=ss.special_allowance,
            pf_deduction=ss.pf_deduction, esi_deduction=ss.esi_deduction, tax_deduction=ss.tax_deduction,
            status="approved",
        )
        count += 1
    PayrollRun.objects.create(school=school, month=today.month, year=today.year, status="completed", payslip_count=count, total_amount=0, processed_by=request.user, processed_on=timezone.now())
    messages.success(request, f"Payroll run completed for {count} employees.")
    return redirect("payroll:home")
