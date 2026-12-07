"""SaaS Super Admin portal — manage tenant schools, subscriptions, billing, support."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, Count
from django.utils import timezone
from django.contrib import messages
from decimal import Decimal
from users.decorators import role_required
from tenants.models import School
from students.models import Student
from users.models import User
from fees.models import FeePayment
from .models import SubscriptionInvoice, SupportTicket


@role_required("super_admin")
def home(request):
    schools = School.objects.all().order_by("-created_at")
    total_students = Student.objects.count()
    total_users = User.objects.count()
    active_subs = schools.filter(status="active").count()
    trial = schools.filter(status="trial").count()
    mrr = Decimal(0)  # placeholder
    for s in schools.filter(status="active"):
        mrr += Decimal({"trial": 0, "starter": 4999, "growth": 14999, "enterprise": 49999}.get(s.plan, 0))
    return render(request, "saas_admin/home.html", {
        "schools": schools,
        "total_schools": schools.count(),
        "total_students": total_students,
        "total_users": total_users,
        "active_subs": active_subs,
        "trial": trial,
        "mrr": mrr,
    })


@role_required("super_admin")
def school_detail(request, pk):
    school = get_object_or_404(School, pk=pk)
    # Allow super admin to "view as" this school
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "activate":
            school.status = "active"
            school.save()
            messages.success(request, f"{school.name} activated.")
        elif action == "suspend":
            school.status = "suspended"
            school.save()
            messages.warning(request, f"{school.name} suspended.")
        elif action == "view_as":
            request.session["super_admin_school_id"] = str(school.id)
            return redirect("/")
        return redirect("saas_admin:school_detail", pk=school.pk)
    students = Student.objects.filter(school=school).count()
    users = User.objects.filter(school=school).count()
    invoices = SubscriptionInvoice.objects.filter(school=school).order_by("-issue_date")
    return render(request, "saas_admin/school_detail.html", {
        "school": school, "students_count": students, "users_count": users, "invoices": invoices,
    })


@role_required("super_admin")
def subscriptions(request):
    invoices = SubscriptionInvoice.objects.all().order_by("-issue_date")
    return render(request, "saas_admin/subscriptions.html", {"invoices": invoices})


@role_required("super_admin")
def support(request):
    tickets = SupportTicket.objects.all().order_by("-created_at")
    return render(request, "saas_admin/support.html", {"tickets": tickets})


@role_required("super_admin")
def school_create(request):
    if request.method == "POST":
        from django.utils.text import slugify
        school = School.objects.create(
            name=request.POST.get("name"),
            code=slugify(request.POST.get("code") or request.POST.get("name")),
            city=request.POST.get("city", ""),
            state=request.POST.get("state", ""),
            phone=request.POST.get("phone", ""),
            email=request.POST.get("email", ""),
            affiliation=request.POST.get("affiliation", ""),
            plan=request.POST.get("plan", "trial"),
            status=request.POST.get("status", "trial"),
            max_students=int(request.POST.get("max_students", 500)),
            max_users=int(request.POST.get("max_users", 50)),
        )
        # Create admin user for the school
        admin_email = request.POST.get("admin_email")
        if admin_email:
            from users.models import User
            u = User.objects.create_user(
                email=admin_email,
                password=request.POST.get("admin_password", "changeme123"),
                first_name=request.POST.get("admin_first_name", "School"),
                last_name=request.POST.get("admin_last_name", "Admin"),
                school=school, role="principal",
            )
        messages.success(request, f"School {school.name} onboarded.")
        return redirect("saas_admin:school_detail", pk=school.pk)
    return render(request, "saas_admin/school_form.html", {
        "plan_choices": School.Plan.choices, "status_choices": School.Status.choices,
    })
