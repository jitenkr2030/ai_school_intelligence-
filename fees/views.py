"""Fees app — invoices, payments, financial intelligence."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum
from django.utils import timezone
from decimal import Decimal
from django.contrib import messages
from users.decorators import module_required
from students.models import Student, Class
from .models import FeeStructure, FeeInvoice, FeePayment, FeeDiscount, Expense, Budget


def _school(request):
    return getattr(request, "school", None)


@module_required("fees")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    today = timezone.localdate()
    invoices = FeeInvoice.objects.filter(school=school).order_by("-issue_date")
    collected_month = FeePayment.objects.filter(invoice__school=school, payment_date__month=today.month, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    outstanding = Decimal(0)
    overdue_count = 0
    for inv in invoices.filter(status__in=["issued", "partial", "overdue"]):
        outstanding += inv.balance
        if inv.status == "overdue":
            overdue_count += 1
    expenses_month = Expense.objects.filter(school=school, date__month=today.month, date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    recent_payments = FeePayment.objects.filter(invoice__school=school).order_by("-payment_date")[:10]
    return render(request, "fees/home.html", {
        "invoices": invoices[:20], "total_invoices": invoices.count(),
        "collected_month": collected_month, "outstanding": outstanding,
        "overdue_count": overdue_count, "expenses_month": expenses_month,
        "recent_payments": recent_payments,
    })


@module_required("fees")
def invoice_list(request):
    school = _school(request)
    status = request.GET.get("status")
    qs = FeeInvoice.objects.filter(school=school).order_by("-issue_date")
    if status:
        qs = qs.filter(status=status)
    return render(request, "fees/invoice_list.html", {
        "invoices": qs, "status_filter": status or "",
        "status_choices": FeeInvoice.Status.choices,
    })


@module_required("fees")
def invoice_detail(request, pk):
    school = _school(request)
    inv = get_object_or_404(FeeInvoice, pk=pk, school=school)
    payments = inv.payments.order_by("-payment_date")
    fee_components = []
    labels = [
        ("admission_fee", "Admission Fee"), ("tuition_fee", "Tuition Fee"), ("exam_fee", "Exam Fee"),
        ("library_fee", "Library Fee"), ("lab_fee", "Lab Fee"), ("activity_fee", "Activity Fee"),
        ("transport_fee", "Transport Fee"), ("hostel_fee", "Hostel Fee"),
    ]
    for field, label in labels:
        val = getattr(inv, field, Decimal(0)) or Decimal(0)
        if val:
            fee_components.append((label, val))
    if request.method == "POST":
        amount = request.POST.get("amount")
        mode = request.POST.get("payment_mode", "cash")
        ref = request.POST.get("reference_no", "")
        if amount:
            FeePayment.objects.create(invoice=inv, amount=amount, payment_mode=mode, reference_no=ref, received_by=request.user)
            paid = inv.paid_amount + Decimal(amount)
            if paid >= inv.total_amount:
                inv.status = "paid"
            elif paid > 0:
                inv.status = "partial"
            inv.save()
            messages.success(request, f"Payment of ₹{amount} recorded.")
        return redirect("fees:invoice_detail", pk=inv.pk)
    return render(request, "fees/invoice_detail.html", {
        "inv": inv, "payments": payments, "payment_modes": FeePayment.PaymentMode.choices,
        "fee_components": fee_components,
    })


@module_required("fees")
def invoice_create(request):
    school = _school(request)
    students = Student.objects.filter(school=school, status="active").order_by("admission_number")
    if request.method == "POST":
        student_id = request.POST.get("student")
        student = Student.objects.filter(pk=student_id, school=school).first()
        if not student:
            messages.error(request, "Select a student.")
            return redirect("fees:invoice_create")
        # Pull fee structure for class
        fs = FeeStructure.objects.filter(school=school, class_obj=student.class_obj).order_by("-created_at").first()
        inv_no = f"INV-{school.code.upper()}-{FeeInvoice.objects.filter(school=school).count() + 1001}"
        from datetime import timedelta
        inv = FeeInvoice.objects.create(
            school=school, student=student, invoice_number=inv_no,
            academic_year=student.academic_year,
            issue_date=timezone.localdate(),
            due_date=timezone.localdate() + timedelta(days=30),
            admission_fee=getattr(fs, "admission_fee", 0) if fs else 0,
            tuition_fee=getattr(fs, "tuition_fee", 0) if fs else 0,
            exam_fee=getattr(fs, "exam_fee", 0) if fs else 0,
            library_fee=getattr(fs, "library_fee", 0) if fs else 0,
            lab_fee=getattr(fs, "lab_fee", 0) if fs else 0,
            activity_fee=getattr(fs, "activity_fee", 0) if fs else 0,
            transport_fee=getattr(fs, "transport_fee", 0) if fs else 0,
            hostel_fee=getattr(fs, "hostel_fee", 0) if fs else 0,
            status="issued",
        )
        messages.success(request, f"Invoice {inv.invoice_number} created.")
        return redirect("fees:invoice_detail", pk=inv.pk)
    return render(request, "fees/invoice_create.html", {"students": students})


@module_required("fees")
def expense_list(request):
    school = _school(request)
    expenses = Expense.objects.filter(school=school).order_by("-date")
    return render(request, "fees/expense_list.html", {"expenses": expenses, "category_choices": Expense.Category.choices})
