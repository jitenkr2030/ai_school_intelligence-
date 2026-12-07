"""Role-based dashboards with KPIs."""
from django.db.models import Sum, Count, Q, F
from django.utils import timezone
from decimal import Decimal
from datetime import timedelta

from django.shortcuts import render, redirect
from users.decorators import module_required


def role_dashboard(request):
    """Routes the user to their role's dashboard."""
    user = request.user
    if not user.is_authenticated:
        return redirect("/login/?next=/")
    if user.is_super_admin:
        return redirect("/saas-admin/")
    role = user.role
    # Role-specific routing
    handlers = {
        "principal": _principal_dashboard,
        "vice_principal": _principal_dashboard,
        "administrator": _principal_dashboard,
        "owner": _owner_dashboard,
        "chairman": _owner_dashboard,
        "accountant": _accountant_dashboard,
        "admission_manager": _admission_dashboard,
        "teacher": _teacher_dashboard,
        "class_teacher": _teacher_dashboard,
        "hod": _teacher_dashboard,
        "transport_manager": _transport_dashboard,
        "security_officer": _security_dashboard,
        "parent": _parent_dashboard,
        "student": _student_dashboard,
        "hr_manager": _hr_dashboard,
        "librarian": _principal_dashboard,
        "lab_incharge": _principal_dashboard,
        "auditor": _accountant_dashboard,
        "staff": _principal_dashboard,
    }
    return handlers.get(role, _principal_dashboard)(request)


# ---------- Helpers ----------

def _today():
    return timezone.localdate()

def _school_filter(request):
    school = getattr(request, "school", None)
    if not school:
        return None
    return {"school": school}


# ---------- Principal Dashboard ----------

def _principal_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from students.models import Student
    from attendance.models import Attendance
    from fees.models import FeeInvoice, FeePayment, Expense
    from staff.models import Employee
    from admissions.models import Enquiry
    from safety.models import Incident, Camera
    from transport.models import Bus, Trip

    today = _today()
    students = Student.objects.filter(school=school, status="active")
    total_students = students.count()
    today_att = Attendance.objects.filter(student__school=school, date=today, status="present").count()
    today_absent = Attendance.objects.filter(student__school=school, date=today, status="absent").count()
    staff_count = Employee.objects.filter(school=school, status="active").count()
    teacher_count = Employee.objects.filter(school=school, status="active", is_teacher=True).count()
    admissions_this_month = Enquiry.objects.filter(school=school, status="admitted", created_at__month=today.month, created_at__year=today.year).count()
    open_incidents = Incident.objects.filter(school=school, status__in=["open", "investigating", "action_pending"]).count()
    offline_cameras = Camera.objects.filter(school=school, status="offline").count()
    total_cameras = Camera.objects.filter(school=school).count()

    # Financials
    from django.db.models import Sum
    collected_month = FeePayment.objects.filter(invoice__school=school, payment_date__month=today.month, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    outstanding = Decimal(0)
    for inv in FeeInvoice.objects.filter(school=school, status__in=["issued", "partial", "overdue"]):
        outstanding += inv.balance
    expenses_month = Expense.objects.filter(school=school, date__month=today.month, date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)

    # Class-wise enrollment
    from students.models import Class
    classes = Class.objects.filter(school=school).annotate(student_count=Count("students", filter=Q(students__status="active")))

    # Recent incidents
    recent_incidents = Incident.objects.filter(school=school).order_by("-created_at")[:5]

    # Enquiries
    new_enquiries = Enquiry.objects.filter(school=school, status="new").count()

    ctx = {
        "dashboard_role": "Principal / Operations",
        "kpi_cards": [
            {"label": "Total Students", "value": total_students, "sub": f"{today_att} present today", "color": "brand"},
            {"label": "Today's Attendance", "value": f"{today_att}/{total_students}", "sub": f"{today_absent} absent", "color": "green"},
            {"label": "Teaching Staff", "value": teacher_count, "sub": f"{staff_count} total employees", "color": "purple"},
            {"label": "Admissions (Month)", "value": admissions_this_month, "sub": f"{new_enquiries} new enquiries", "color": "amber"},
            {"label": "Fee Collected (Month)", "value": f"₹{collected_month:,.0f}", "sub": f"₹{outstanding:,.0f} outstanding", "color": "emerald"},
            {"label": "Open Incidents", "value": open_incidents, "sub": f"{offline_cameras}/{total_cameras} cameras offline", "color": "red"},
        ],
        "classes": classes,
        "recent_incidents": recent_incidents,
        "expenses_month": expenses_month,
    }
    return render(request, "dashboard/principal.html", ctx)


# ---------- Owner / Chairman Dashboard ----------

def _owner_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from students.models import Student
    from fees.models import FeeInvoice, FeePayment, Expense
    from staff.models import Employee
    from payroll.models import Payslip
    from admissions.models import Enquiry

    today = _today()
    from django.db.models import Sum
    total_students = Student.objects.filter(school=school, status="active").count()
    total_staff = Employee.objects.filter(school=school, status="active").count()
    collected_month = FeePayment.objects.filter(invoice__school=school, payment_date__month=today.month, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    collected_last_month_dt = today.replace(day=1) - timedelta(days=1)
    collected_last_month = FeePayment.objects.filter(invoice__school=school, payment_date__month=collected_last_month_dt.month, payment_date__year=collected_last_month_dt.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    outstanding = Decimal(0)
    for inv in FeeInvoice.objects.filter(school=school, status__in=["issued", "partial", "overdue"]):
        outstanding += inv.balance
    expenses_month = Expense.objects.filter(school=school, date__month=today.month, date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    salary_month = Payslip.objects.filter(school=school, month=today.month, year=today.year).aggregate(t=Sum("basic")+Sum("hra")+Sum("da")+Sum("transport_allowance")+Sum("medical_allowance")+Sum("special_allowance")+Sum("overtime"))["t"] or Decimal(0)
    enquiries_month = Enquiry.objects.filter(school=school, created_at__month=today.month, created_at__year=today.year).count()
    admissions_month = Enquiry.objects.filter(school=school, status="admitted", created_at__month=today.month, created_at__year=today.year).count()
    conversion = (admissions_month / enquiries_month * 100) if enquiries_month else 0

    cost_per_student = (expenses_month / total_students) if total_students else 0
    revenue_per_student = (collected_month / total_students) if total_students else 0
    salary_ratio = (salary_month / collected_month * 100) if collected_month else 0

    ctx = {
        "dashboard_role": "Owner / Chairman — Strategic KPIs",
        "kpi_cards": [
            {"label": "Active Students", "value": total_students, "sub": f"{total_staff} employees", "color": "brand"},
            {"label": "Revenue (Month)", "value": f"₹{collected_month:,.0f}", "sub": f"vs ₹{collected_last_month:,.0f} last month", "color": "emerald"},
            {"label": "Outstanding Fees", "value": f"₹{outstanding:,.0f}", "sub": "across all classes", "color": "amber"},
            {"label": "Expenses (Month)", "value": f"₹{expenses_month:,.0f}", "sub": f"Salaries ₹{salary_month:,.0f}", "color": "red"},
            {"label": "Cost / Student", "value": f"₹{cost_per_student:,.0f}", "sub": f"Rev/Student ₹{revenue_per_student:,.0f}", "color": "purple"},
            {"label": "Admission Conversion", "value": f"{conversion:.1f}%", "sub": f"{admissions_month} of {enquiries_month} enquiries", "color": "pink"},
        ],
        "salary_ratio": salary_ratio,
        "enquiries_month": enquiries_month,
        "admissions_month": admissions_month,
    }
    return render(request, "dashboard/owner.html", ctx)


# ---------- Accountant Dashboard ----------

def _accountant_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from students.models import Student, Class
    from fees.models import FeeInvoice, FeePayment, Expense
    from django.db.models import Sum
    today = _today()
    collected_today = FeePayment.objects.filter(invoice__school=school, payment_date=today).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    collected_month = FeePayment.objects.filter(invoice__school=school, payment_date__month=today.month, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    outstanding = Decimal(0)
    overdue = Decimal(0)
    invoices_overdue = 0
    for inv in FeeInvoice.objects.filter(school=school, status__in=["issued", "partial", "overdue"]):
        outstanding += inv.balance
        if inv.status == "overdue":
            overdue += inv.balance
            invoices_overdue += 1
    expenses_month = Expense.objects.filter(school=school, date__month=today.month, date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
    # Class-wise outstanding
    class_outstanding = []
    for c in Class.objects.filter(school=school):
        amt = Decimal(0)
        for inv in FeeInvoice.objects.filter(student__class_obj=c, status__in=["issued", "partial", "overdue"]):
            amt += inv.balance
        if amt:
            class_outstanding.append({"name": c.name, "amount": amt})
    class_outstanding.sort(key=lambda x: -x["amount"])
    recent_payments = FeePayment.objects.filter(invoice__school=school).order_by("-payment_date")[:10]
    ctx = {
        "dashboard_role": "Accountant — Fees & Finance",
        "kpi_cards": [
            {"label": "Collected Today", "value": f"₹{collected_today:,.0f}", "sub": "all payment modes", "color": "emerald"},
            {"label": "Collected (Month)", "value": f"₹{collected_month:,.0f}", "sub": "fees + others", "color": "brand"},
            {"label": "Total Outstanding", "value": f"₹{outstanding:,.0f}", "sub": f"₹{overdue:,.0f} overdue", "color": "amber"},
            {"label": "Overdue Invoices", "value": invoices_overdue, "sub": "needs follow-up", "color": "red"},
            {"label": "Expenses (Month)", "value": f"₹{expenses_month:,.0f}", "sub": "all categories", "color": "purple"},
        ],
        "class_outstanding": class_outstanding,
        "recent_payments": recent_payments,
    }
    return render(request, "dashboard/accountant.html", ctx)


# ---------- Admission Dashboard ----------

def _admission_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from admissions.models import Enquiry
    from students.models import Class
    today = _today()
    enquiries = Enquiry.objects.filter(school=school)
    new = enquiries.filter(status="new").count()
    contacted = enquiries.filter(status="contacted").count()
    follow_up = enquiries.filter(status__in=["follow_up", "contacted"]).count()
    admitted = enquiries.filter(status="admitted").count()
    admitted_month = enquiries.filter(status="admitted", created_at__month=today.month, created_at__year=today.year).count()
    total = enquiries.count()
    conversion = (admitted / total * 100) if total else 0
    # Source breakdown
    by_source = enquiries.values("source").annotate(c=Count("id")).order_by("-c")
    source_data = [{"name": s["source"], "count": s["c"]} for s in by_source]
    # Class demand
    class_demand = []
    for c in Class.objects.filter(school=school):
        cnt = enquiries.filter(class_applying=c).count()
        if cnt:
            class_demand.append({"name": c.name, "count": cnt})
    class_demand.sort(key=lambda x: -x["count"])
    recent = enquiries.order_by("-created_at")[:10]
    ctx = {
        "dashboard_role": "Admissions CRM",
        "kpi_cards": [
            {"label": "Total Enquiries", "value": total, "sub": f"{new} new", "color": "brand"},
            {"label": "In Follow-up", "value": follow_up, "sub": f"{contacted} contacted", "color": "amber"},
            {"label": "Admitted", "value": admitted, "sub": f"{admitted_month} this month", "color": "emerald"},
            {"label": "Conversion Rate", "value": f"{conversion:.1f}%", "sub": "enquiry to admission", "color": "purple"},
        ],
        "source_data": source_data,
        "class_demand": class_demand,
        "recent": recent,
    }
    return render(request, "dashboard/admission.html", ctx)


# ---------- Teacher Dashboard ----------

def _teacher_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from students.models import Student
    from attendance.models import Attendance
    from academics.models import Homework, SubjectTeacher, Mark
    from students.models import Section
    today = _today()
    user = request.user
    sections = Section.objects.filter(class_teacher=user)
    teaching = SubjectTeacher.objects.filter(teacher=user, is_active=True).select_related("subject", "class_obj", "section")
    today_classes = []  # timetable lookup omitted for brevity; expose teaching assignments
    student_count = sum(t.section.students.filter(status="active").count() for t in teaching if t.section) if teaching else 0
    homework_pending = Homework.objects.filter(teacher=user, is_completed=False).count()
    students_at_risk = []
    for t in teaching:
        if not t.section:
            continue
        for s in t.section.students.filter(status="active"):
            absent_count = Attendance.objects.filter(student=s, status="absent", date__month=today.month, date__year=today.year).count()
            if absent_count >= 5:
                students_at_risk.append({"student": s, "absent": absent_count, "subject": t.subject.name, "class": t.class_obj.name})
    recent_marks = Mark.objects.filter(entered_by=user).order_by("-entered_at")[:8]
    ctx = {
        "dashboard_role": f"Teacher — {user.get_full_name() or user.email}",
        "teaching_assignments": teaching,
        "sections": sections,
        "student_count": student_count,
        "homework_pending": homework_pending,
        "students_at_risk": students_at_risk[:10],
        "recent_marks": recent_marks,
    }
    return render(request, "dashboard/teacher.html", ctx)


# ---------- Transport Dashboard ----------

def _transport_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from transport.models import Bus, Route, Trip, Maintenance, Driver
    from students.models import Student
    today = _today()
    buses = Bus.objects.filter(school=school)
    routes = Route.objects.filter(school=school)
    today_trips = Trip.objects.filter(route__school=school, trip_date=today)
    completed = today_trips.filter(status="completed").count()
    running = today_trips.filter(status="running").count()
    delayed = today_trips.filter(status="delayed").count()
    total_allocations = sum(r.allocations.filter(is_active=True).count() for r in routes)
    pending_maintenance = Maintenance.objects.filter(bus__school=school, date__lt=today).count() + Maintenance.objects.filter(bus__school=school).count()
    drivers_count = Driver.objects.filter(school=school, is_active=True).count()
    ctx = {
        "dashboard_role": "Transport Manager",
        "kpi_cards": [
            {"label": "Active Buses", "value": buses.filter(is_active=True).count(), "sub": f"{drivers_count} drivers", "color": "brand"},
            {"label": "Active Routes", "value": routes.filter(is_active=True).count(), "sub": f"{total_allocations} students allocated", "color": "purple"},
            {"label": "Today's Trips", "value": today_trips.count(), "sub": f"{completed} done · {running} running", "color": "emerald"},
            {"label": "Delayed Trips", "value": delayed, "sub": "needs attention", "color": "amber" if delayed else "emerald"},
        ],
        "buses": buses,
        "routes": routes,
        "today_trips": today_trips,
    }
    return render(request, "dashboard/transport.html", ctx)


# ---------- Security Dashboard ----------

def _security_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from safety.models import Camera, CameraAlert, Incident
    today = _today()
    cameras = Camera.objects.filter(school=school)
    online = cameras.filter(status="online").count()
    offline = cameras.filter(status="offline").count()
    alerts = CameraAlert.objects.filter(camera__school=school).order_by("-timestamp")[:20]
    unreviewed_alerts = CameraAlert.objects.filter(camera__school=school, reviewed=False).count()
    open_incidents = Incident.objects.filter(school=school, status__in=["open", "investigating", "action_pending"])
    critical = open_incidents.filter(severity="critical").count()
    high = open_incidents.filter(severity="high").count()
    ctx = {
        "dashboard_role": "Security Officer — Campus Safety",
        "kpi_cards": [
            {"label": "Total Cameras", "value": cameras.count(), "sub": f"{online} online · {offline} offline", "color": "brand"},
            {"label": "Unreviewed Alerts", "value": unreviewed_alerts, "sub": "needs human review", "color": "amber"},
            {"label": "Open Incidents", "value": open_incidents.count(), "sub": f"{critical} critical · {high} high", "color": "red"},
            {"label": "Critical Today", "value": open_incidents.filter(incident_date=today).count(), "sub": "today's incidents", "color": "red"},
        ],
        "cameras": cameras,
        "alerts": alerts,
        "open_incidents": open_incidents,
    }
    return render(request, "dashboard/security.html", ctx)


# ---------- Parent Dashboard ----------

def _parent_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from students.models import Guardian, Student
    from attendance.models import Attendance
    from fees.models import FeeInvoice, FeePayment
    from academics.models import Mark
    today = _today()
    guardians = Guardian.objects.filter(linked_user=request.user, is_primary=True)
    children = Student.objects.filter(guardians__in=guardians).distinct() if guardians.exists() else Student.objects.none()
    if not children.exists():
        # Fallback: if user is directly linked to students
        children = Student.objects.filter(linked_user=request.user)
    child_data = []
    for c in children:
        att_present = Attendance.objects.filter(student=c, status="present", date__month=today.month, date__year=today.year).count()
        att_total = Attendance.objects.filter(student=c, date__month=today.month, date__year=today.year).count()
        att_pct = (att_present / att_total * 100) if att_total else 0
        outstanding = Decimal(0)
        for inv in FeeInvoice.objects.filter(student=c, status__in=["issued", "partial", "overdue"]):
            outstanding += inv.balance
        recent_marks = Mark.objects.filter(student=c).order_by("-entered_at")[:5]
        child_data.append({
            "student": c,
            "att_present": att_present,
            "att_total": att_total,
            "att_pct": att_pct,
            "outstanding": outstanding,
            "recent_marks": recent_marks,
        })
    ctx = {
        "dashboard_role": "Parent Portal",
        "child_data": child_data,
    }
    return render(request, "dashboard/parent.html", ctx)


# ---------- Student Dashboard ----------

def _student_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from students.models import Student
    from attendance.models import Attendance
    from academics.models import Mark, Homework
    from fees.models import FeeInvoice
    today = _today()
    student = Student.objects.filter(linked_user=request.user).first()
    if not student:
        return render(request, "dashboard/no_student_profile.html", {})
    att_present = Attendance.objects.filter(student=student, status="present", date__month=today.month, date__year=today.year).count()
    att_total = Attendance.objects.filter(student=student, date__month=today.month, date__year=today.year).count()
    att_pct = (att_present / att_total * 100) if att_total else 0
    recent_marks = Mark.objects.filter(student=student).order_by("-entered_at")[:5]
    homework = Homework.objects.filter(class_obj=student.class_obj, section=student.section, due_date__gte=today).order_by("due_date")[:5]
    outstanding = Decimal(0)
    for inv in FeeInvoice.objects.filter(student=student, status__in=["issued", "partial", "overdue"]):
        outstanding += inv.balance
    ctx = {
        "dashboard_role": f"Student — {student.full_name}",
        "student": student,
        "att_present": att_present,
        "att_total": att_total,
        "att_pct": att_pct,
        "recent_marks": recent_marks,
        "homework": homework,
        "outstanding": outstanding,
    }
    return render(request, "dashboard/student.html", ctx)


# ---------- HR Dashboard ----------

def _hr_dashboard(request):
    school = getattr(request, "school", None)
    if not school:
        return render(request, "dashboard/no_school.html", {})
    from staff.models import Employee, Department, StaffLeave, StaffAttendance
    from payroll.models import Payslip
    today = _today()
    total_emp = Employee.objects.filter(school=school, status="active").count()
    teachers = Employee.objects.filter(school=school, status="active", is_teacher=True).count()
    on_leave_today = StaffAttendance.objects.filter(employee__school=school, date=today, status="leave").count()
    pending_leaves = StaffLeave.objects.filter(employee__school=school, status="pending").count()
    departments = Department.objects.filter(school=school).annotate(emp_count=Count("employees", filter=Q(employees__status="active")))
    salary_month = Payslip.objects.filter(school=school, month=today.month, year=today.year).aggregate(
        t=Sum("basic") + Sum("hra") + Sum("da") + Sum("transport_allowance") + Sum("medical_allowance") + Sum("special_allowance")
    )["t"] or Decimal(0)
    ctx = {
        "dashboard_role": "HR Manager",
        "kpi_cards": [
            {"label": "Total Employees", "value": total_emp, "sub": f"{teachers} teachers", "color": "brand"},
            {"label": "On Leave Today", "value": on_leave_today, "sub": "across all depts", "color": "amber"},
            {"label": "Pending Leave Requests", "value": pending_leaves, "sub": "needs approval", "color": "purple"},
            {"label": "Salary (Month)", "value": f"₹{salary_month:,.0f}", "sub": "gross payroll", "color": "emerald"},
        ],
        "departments": departments,
    }
    return render(request, "dashboard/hr.html", ctx)


# Dashboard namespace (used by home route when super admin clicks a school)
def dashboard_home(request):
    return role_dashboard(request)
