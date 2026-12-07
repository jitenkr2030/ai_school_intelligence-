"""Staff & HR app — employees, departments, leaves."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Q
from django.contrib import messages
from users.decorators import module_required
from .models import Department, Designation, Employee, StaffAttendance, StaffLeave


def _school(request):
    return getattr(request, "school", None)


@module_required("staff")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    employees = Employee.objects.filter(school=school)
    departments = Department.objects.filter(school=school).annotate(emp_count=Count("employees", filter=Q(employees__status="active")))
    pending_leaves = StaffLeave.objects.filter(employee__school=school, status="pending").count()
    return render(request, "staff/home.html", {
        "employees": employees.order_by("first_name")[:50],
        "total_employees": employees.filter(status="active").count(),
        "total_teachers": employees.filter(status="active", is_teacher=True).count(),
        "departments": departments,
        "pending_leaves": pending_leaves,
    })


@module_required("staff")
def employee_list(request):
    school = _school(request)
    qs = Employee.objects.filter(school=school).order_by("first_name")
    is_teacher = request.GET.get("is_teacher")
    if is_teacher == "1":
        qs = qs.filter(is_teacher=True)
    return render(request, "staff/employee_list.html", {"employees": qs, "is_teacher_filter": is_teacher or ""})


@module_required("staff")
def employee_detail(request, pk):
    school = _school(request)
    emp = get_object_or_404(Employee, pk=pk, school=school)
    leaves = emp.staff_leaves.order_by("-applied_on")[:10]
    attendance = emp.attendance_records.order_by("-date")[:20]
    return render(request, "staff/employee_detail.html", {
        "emp": emp, "leaves": leaves, "attendance": attendance,
    })


@module_required("staff")
def leaves(request):
    school = _school(request)
    leaves = StaffLeave.objects.filter(employee__school=school).order_by("-applied_on")
    if request.method == "POST":
        leave_id = request.POST.get("leave_id")
        decision = request.POST.get("decision")
        leave = StaffLeave.objects.filter(pk=leave_id, employee__school=school).first()
        if leave and decision in ("approved", "rejected"):
            leave.status = decision
            leave.decided_by = request.user
            leave.decided_on = timezone.now()
            leave.save()
            messages.success(request, f"Leave {decision}.")
        return redirect("staff:leaves")
    return render(request, "staff/leaves.html", {"leaves": leaves})


from django.utils import timezone
