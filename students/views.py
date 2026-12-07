"""Students app — list, detail, create, edit."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.contrib import messages
from users.decorators import module_required
from tenants.models import AcademicYear
from .models import Student, Guardian, StudentDocument, StudentStatusChange


def _school(request):
    return getattr(request, "school", None)


@module_required("students")
def home(request):
    return redirect("students:list")


@module_required("students")
def student_list(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    qs = Student.objects.filter(school=school)
    q = request.GET.get("q")
    cls = request.GET.get("class")
    status = request.GET.get("status")
    if q:
        qs = qs.filter(Q(admission_number__icontains=q) | Q(first_name__icontains=q) | Q(last_name__icontains=q))
    if cls:
        qs = qs.filter(class_obj_id=cls)
    if status:
        qs = qs.filter(status=status)
    qs = qs.select_related("class_obj", "section")
    from students.models import Class
    classes = Class.objects.filter(school=school)
    return render(request, "students/list.html", {
        "students": qs.order_by("admission_number"),
        "classes": classes,
        "q": q or "",
        "cls_filter": cls or "",
        "status_filter": status or "",
        "status_choices": Student.Status.choices,
    })


@module_required("students")
def student_detail(request, pk):
    school = _school(request)
    student = get_object_or_404(Student, pk=pk, school=school)
    guardians = student.guardians.all()
    documents = student.documents.all()
    status_changes = student.status_changes.all()
    attendance_records = student.attendance_records.order_by("-date")[:20]
    marks = student.marks.select_related("exam", "subject").order_by("-entered_at")[:20]
    fee_invoices = student.fee_invoices.all()
    from django.db.models import Sum
    total_paid = sum(p.amount for inv in fee_invoices for p in inv.payments.all())
    total_due = sum(inv.balance for inv in fee_invoices)
    return render(request, "students/detail.html", {
        "student": student,
        "guardians": guardians,
        "documents": documents,
        "status_changes": status_changes,
        "attendance_records": attendance_records,
        "marks": marks,
        "fee_invoices": fee_invoices,
        "total_paid": total_paid,
        "total_due": total_due,
    })


@module_required("students")
def student_create(request):
    school = _school(request)
    from students.models import Class, Section
    classes = Class.objects.filter(school=school, is_active=True)
    sections = Section.objects.filter(class_obj__school=school)
    ay = AcademicYear.objects.filter(school=school, is_current=True).first()
    if request.method == "POST":
        adm_no = f"{school.code.upper()}{Student.objects.filter(school=school).count() + 1001:04d}"
        student = Student.objects.create(
            school=school,
            branch=school.branches.first(),
            admission_number=adm_no,
            first_name=request.POST.get("first_name", "").strip(),
            last_name=request.POST.get("last_name", "").strip(),
            gender=request.POST.get("gender", "M"),
            date_of_birth=request.POST.get("date_of_birth") or None,
            admission_date=request.POST.get("admission_date") or None,
            class_obj_id=request.POST.get("class_obj") or None,
            section_id=request.POST.get("section") or None,
            roll_number=request.POST.get("roll_number", ""),
            blood_group=request.POST.get("blood_group", ""),
            address_line1=request.POST.get("address_line1", ""),
            city=request.POST.get("city", ""),
            state=request.POST.get("state", ""),
            pincode=request.POST.get("pincode", ""),
            emergency_contact_name=request.POST.get("emergency_contact_name", ""),
            emergency_contact_phone=request.POST.get("emergency_contact_phone", ""),
            previous_school=request.POST.get("previous_school", ""),
            previous_class=request.POST.get("previous_class", ""),
            status="active",
            academic_year=ay,
        )
        # Primary guardian
        gname = request.POST.get("guardian_name", "").strip()
        if gname:
            Guardian.objects.create(
                student=student,
                name=gname,
                relation=request.POST.get("guardian_relation", "father"),
                phone=request.POST.get("guardian_phone", ""),
                email=request.POST.get("guardian_email", ""),
                occupation=request.POST.get("guardian_occupation", ""),
                is_primary=True,
            )
        messages.success(request, f"Student {student.full_name} created with admission number {student.admission_number}.")
        return redirect("students:detail", pk=student.pk)
    return render(request, "students/form.html", {
        "classes": classes,
        "sections": sections,
        "gender_choices": Student.Gender.choices,
    })


@module_required("students")
def student_status_change(request, pk):
    """Record a lifecycle change (promotion, transfer, withdrawal)."""
    school = _school(request)
    student = get_object_or_404(Student, pk=pk, school=school)
    if request.method == "POST":
        new_status = request.POST.get("to_status")
        if new_status and new_status in dict(Student.Status.choices):
            StudentStatusChange.objects.create(
                student=student,
                from_status=student.status,
                to_status=new_status,
                reason=request.POST.get("reason", ""),
                notes=request.POST.get("notes", ""),
                effective_date=request.POST.get("effective_date") or None,
                recorded_by=request.user,
            )
            student.status = new_status
            student.save()
            messages.success(request, f"Status updated to {student.get_status_display()}.")
        return redirect("students:detail", pk=student.pk)
    return render(request, "students/status_change.html", {
        "student": student,
        "status_choices": Student.Status.choices,
    })
