"""Academics app — classes, exams, marks, timetable."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Avg, Q
from django.contrib import messages
from users.decorators import module_required
from tenants.models import AcademicYear
from students.models import Class, Section, Student
from .models import Subject, SubjectTeacher, Period, Timetable, Exam, ExamSubject, Mark, Homework, LessonPlan


def _school(request):
    return getattr(request, "school", None)


@module_required("academics")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    classes = Class.objects.filter(school=school)
    subjects = Subject.objects.filter(school=school)
    exams = Exam.objects.filter(school=school).order_by("-start_date")[:5]
    ay = AcademicYear.objects.filter(school=school, is_current=True).first()
    return render(request, "academics/home.html", {
        "classes": classes,
        "subjects": subjects,
        "exams": exams,
        "academic_year": ay,
    })


@module_required("academics")
def exam_list(request):
    school = _school(request)
    exams = Exam.objects.filter(school=school).order_by("-start_date")
    return render(request, "academics/exam_list.html", {"exams": exams})


@module_required("academics")
def exam_detail(request, pk):
    school = _school(request)
    exam = get_object_or_404(Exam, pk=pk, school=school)
    exam_subjects = exam.subjects_in_exam.all()
    marks = Mark.objects.filter(exam=exam).select_related("student", "subject")
    # Subject-wise averages
    subject_stats = []
    for es in exam_subjects:
        avg = marks.filter(subject=es.subject).aggregate(a=Avg("marks_obtained"))["a"] or 0
        passed = marks.filter(subject=es.subject, marks_obtained__gte=es.pass_marks).count()
        total = marks.filter(subject=es.subject).count()
        subject_stats.append({
            "subject": es.subject,
            "avg": round(avg, 2),
            "passed": passed,
            "total": total,
            "pass_pct": (passed / total * 100) if total else 0,
        })
    return render(request, "academics/exam_detail.html", {
        "exam": exam,
        "exam_subjects": exam_subjects,
        "subject_stats": subject_stats,
        "marks": marks,
    })


@module_required("academics")
def exam_create(request):
    school = _school(request)
    classes = Class.objects.filter(school=school)
    if request.method == "POST":
        ay = AcademicYear.objects.filter(school=school, is_current=True).first()
        exam = Exam.objects.create(
            school=school,
            name=request.POST.get("name"),
            exam_type=request.POST.get("exam_type"),
            academic_year=ay,
            class_obj_id=request.POST.get("class_obj") or None,
            start_date=request.POST.get("start_date"),
            end_date=request.POST.get("end_date") or None,
            is_published=False,
        )
        # Add subjects for the class
        for s in request.POST.getlist("subjects"):
            Subject.objects.filter(pk=s, school=school).exists() and ExamSubject.objects.create(
                exam=exam, subject_id=s, max_marks=int(request.POST.get(f"max_{s}", 100)), pass_marks=int(request.POST.get(f"pass_{s}", 33))
            )
        messages.success(request, f"Exam '{exam.name}' created.")
        return redirect("academics:exam_detail", pk=exam.pk)
    subjects = Subject.objects.filter(school=school)
    return render(request, "academics/exam_form.html", {
        "classes": classes,
        "subjects": subjects,
        "exam_types": Exam.ExamType.choices,
    })


@module_required("academics")
def mark_entry(request, exam_id, subject_id):
    school = _school(request)
    exam = get_object_or_404(Exam, pk=exam_id, school=school)
    subject = get_object_or_404(Subject, pk=subject_id, school=school)
    es = ExamSubject.objects.filter(exam=exam, subject=subject).first()
    if not es:
        messages.error(request, "Subject not part of this exam.")
        return redirect("academics:exam_detail", pk=exam.pk)
    students = list(Student.objects.filter(class_obj=exam.class_obj, status="active").order_by("roll_number"))
    existing = {m.student_id: m.marks_obtained for m in Mark.objects.filter(exam=exam, subject=subject)}
    if request.method == "POST":
        for s in students:
            val = request.POST.get(f"student_{s.id}")
            if val not in (None, ""):
                Mark.objects.update_or_create(
                    student=s, exam=exam, subject=subject,
                    defaults={"marks_obtained": val, "entered_by": request.user, "grade": _grade(float(val), es.max_marks)},
                )
        messages.success(request, "Marks saved.")
        return redirect("academics:exam_detail", pk=exam.pk)
    rows = [{"student": s, "existing": existing.get(s.id)} for s in students]
    return render(request, "academics/mark_entry.html", {
        "exam": exam,
        "subject": subject,
        "exam_subject": es,
        "rows": rows,
    })


def _grade(pct, max_marks):
    pct = (pct / max_marks) * 100 if max_marks else 0
    if pct >= 90: return "A+"
    if pct >= 80: return "A"
    if pct >= 70: return "B"
    if pct >= 60: return "C"
    if pct >= 50: return "D"
    if pct >= 33: return "E"
    return "F"


@module_required("academics")
def timetable(request):
    school = _school(request)
    classes = Class.objects.filter(school=school)
    sections = Section.objects.filter(class_obj__school=school)
    periods = Period.objects.filter(school=school).order_by("order")
    days = [("mon","Mon"),("tue","Tue"),("wed","Wed"),("thu","Thu"),("fri","Fri"),("sat","Sat")]
    cls_id = request.GET.get("class")
    sec_id = request.GET.get("section")
    grid = {}
    if cls_id and sec_id:
        tt = Timetable.objects.filter(class_obj_id=cls_id, section_id=sec_id).select_related("subject", "teacher")
        for t in tt:
            grid.setdefault(t.day_of_week, {})[t.period_id] = t
    return render(request, "academics/timetable.html", {
        "classes": classes, "sections": sections, "periods": periods, "days": days,
        "grid": grid, "cls_id": cls_id, "sec_id": sec_id,
    })


@module_required("academics")
def homework_list(request):
    school = _school(request)
    hw = Homework.objects.filter(class_obj__school=school).order_by("-assigned_on")
    return render(request, "academics/homework_list.html", {"homework": hw})
