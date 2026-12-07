"""Attendance app — daily marking, leave, AI absenteeism."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count, Q
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from students.models import Student, Class, Section
from .models import Attendance, LeaveApplication, AttendanceCorrection, AttendanceSummary


def _school(request):
    return getattr(request, "school", None)


@module_required("attendance")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    today = timezone.localdate()
    students = Student.objects.filter(school=school, status="active")
    present = Attendance.objects.filter(student__school=school, date=today, status="present").count()
    absent = Attendance.objects.filter(student__school=school, date=today, status="absent").count()
    late = Attendance.objects.filter(student__school=school, date=today, status="late").count()
    on_leave = Attendance.objects.filter(student__school=school, date=today, status="leave").count()
    # AI absenteeism: classes with high absence today
    class_attendance = []
    for c in Class.objects.filter(school=school):
        total = students.filter(class_obj=c).count()
        if not total:
            continue
        present_count = Attendance.objects.filter(student__class_obj=c, date=today, status="present").count()
        pct = (present_count / total * 100) if total else 0
        class_attendance.append({"class": c, "present": present_count, "total": total, "pct": pct})
    # Students below 75% this month
    risk_students = []
    month_summaries = AttendanceSummary.objects.filter(student__school=school, year=today.year, month=today.month)
    for s in month_summaries:
        if s.attendance_pct < 75:
            risk_students.append(s)
    return render(request, "attendance/home.html", {
        "today": today,
        "present": present, "absent": absent, "late": late, "on_leave": on_leave,
        "total": students.count(),
        "class_attendance": class_attendance,
        "risk_students": risk_students,
        "pending_leaves": LeaveApplication.objects.filter(school=school, status="pending").count(),
    })


@module_required("attendance")
def mark(request):
    """Bulk mark attendance for a class on a given date."""
    school = _school(request)
    today = timezone.localdate()
    classes = Class.objects.filter(school=school)
    cls_id = request.GET.get("class") or request.POST.get("class")
    sec_id = request.GET.get("section") or request.POST.get("section")
    date_str = request.GET.get("date") or request.POST.get("date") or today.isoformat()
    sections = Section.objects.filter(class_obj_id=cls_id) if cls_id else []
    students = []
    if cls_id:
        qs = Student.objects.filter(class_obj_id=cls_id, status="active").order_by("roll_number")
        if sec_id:
            qs = qs.filter(section_id=sec_id)
        students = list(qs)
    if request.method == "POST" and cls_id:
        from datetime import date as dcls
        att_date = dcls.fromisoformat(date_str)
        for s in students:
            status = request.POST.get(f"student_{s.id}", "present")
            Attendance.objects.update_or_create(
                student=s, date=att_date, period=None,
                defaults={"status": status, "marked_by": request.user, "source": "manual"},
            )
        messages.success(request, f"Attendance saved for {len(students)} students.")
        return redirect(f"/attendance/mark/?class={cls_id}&section={sec_id or ''}&date={date_str}")
    # Existing marks for this date
    existing = {}
    if cls_id and students:
        from datetime import date as dcls
        try:
            att_date = dcls.fromisoformat(date_str)
            existing = {a.student_id: a.status for a in Attendance.objects.filter(student__in=students, date=att_date)}
        except ValueError:
            pass
    rows = [{"student": s, "status": existing.get(s.id, "present")} for s in students]
    return render(request, "attendance/mark.html", {
        "classes": classes, "sections": sections,
        "cls_id": cls_id, "sec_id": sec_id, "date_str": date_str,
        "rows": rows, "status_choices": Attendance.Status.choices,
    })


@module_required("attendance")
def leaves(request):
    school = _school(request)
    leaves = LeaveApplication.objects.filter(school=school).order_by("-applied_on")
    if request.method == "POST":
        leave_id = request.POST.get("leave_id")
        decision = request.POST.get("decision")
        leave = LeaveApplication.objects.filter(pk=leave_id, school=school).first()
        if leave and decision in ("approved", "rejected"):
            leave.status = decision
            leave.decided_by = request.user
            leave.decided_on = timezone.now()
            leave.save()
            messages.success(request, f"Leave {decision}.")
        return redirect("attendance:leaves")
    return render(request, "attendance/leaves.html", {"leaves": leaves})
