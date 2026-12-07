"""Seed realistic demo data for AI School Intelligence.

Usage: python manage.py seed_data
Creates 1 school, ~50 students, 10 teachers + other staff, attendance for the
past 30 days, fee invoices + payments, 2 exams with marks, timetable, parents,
admission enquiries, buses + routes + drivers, cameras + alerts, incidents,
and login accounts for every role in the RBAC matrix.
"""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.hashers import make_password

from tenants.models import School, Branch, AcademicYear
from users.models import User, RolePermission
from students.models import Student, Guardian, Class, Section
from academics.models import Subject, SubjectClass, SubjectTeacher, Period, Timetable, Exam, ExamSubject, Mark, Homework, LessonPlan
from attendance.models import Attendance, AttendanceSummary, LeaveApplication
from fees.models import FeeStructure, FeeInvoice, FeePayment, Expense, Budget
from staff.models import Department, Designation, Employee, StaffAttendance, StaffLeave
from payroll.models import SalaryStructure, Payslip, PayrollRun
from admissions.models import Enquiry, Followup
from transport.models import Bus, Driver, Route, RouteStop, StudentRouteAllocation, Trip
from safety.models import Camera, CameraAlert, Incident, EmergencyContact

FIRST_NAMES_M = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan", "Ananya", "Diya", "Saanvi", "Aadhya", "Pari", "Riya", "Myra", "Anika", "Navya", "Kiara"]
LAST_NAMES = ["Sharma", "Verma", "Gupta", "Patel", "Singh", "Reddy", "Iyer", "Nair", "Mehta", "Rao", "Pillai", "Bose", "Das", "Joshi", "Kulkarni", "Chauhan", "Banerjee", "Mishra", "Pandey", "Yadav"]
CITIES = [("Bengaluru", "Karnataka"), ("Mysuru", "Karnataka"), ("Hubli", "Karnataka")]
SUBJECTS = ["Mathematics", "English", "Hindi", "Science", "Social Science", "Computer Science", "Physics", "Chemistry", "Biology"]
CLASS_NAMES = ["Grade 6", "Grade 7", "Grade 8", "Grade 9", "Grade 10"]
SECTION_LETTERS = ["A", "B"]
EXAM_TYPES = ["unit_test", "half_yearly", "annual"]
EXPENSE_CATS = ["salary", "transport", "infrastructure", "maintenance", "procurement", "utilities", "marketing", "other"]
ROLES_TO_CREATE = ["principal", "vice_principal", "accountant", "admission_manager", "teacher", "hr_manager", "transport_manager", "security_officer", "parent", "student"]


def _d(s):
    return Decimal(str(s))


class Command(BaseCommand):
    help = "Seed demo data for AI School Intelligence"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing data before seeding")

    def handle(self, *args, **opts):
        reset = opts.get("reset")
        if reset:
            self.stdout.write("Resetting existing data…")
            for m in [Student, Employee, User, FeeInvoice, FeePayment, Exam, Mark, Attendance, Enquiry, Bus, Route, Trip, Camera, CameraAlert, Incident, Payslip, PayrollRun, Homework, LessonPlan, Timetable, Subject, Period, Section, Class, SubjectTeacher, Department, Designation, Guardian, Expense, Budget, FeeStructure, SalaryStructure, LeaveApplication, StudentRouteAllocation, EmergencyContact, RouteStop, Driver, AttendanceSummary, Branch, AcademicYear, RolePermission, School]:
                m.objects.all().delete()
            try:
                from saas_admin.models import SubscriptionInvoice, SupportTicket
                SubscriptionInvoice.objects.all().delete()
                SupportTicket.objects.all().delete()
            except Exception:
                pass
            try:
                from ai_assistant.models import AIQuery, AIInsight
                AIQuery.objects.all().delete()
                AIInsight.objects.all().delete()
            except Exception:
                pass
            try:
                from library.models import Book, BookIssue, Reservation
                Book.objects.all().delete()
                BookIssue.objects.all().delete()
                Reservation.objects.all().delete()
            except Exception:
                pass
            try:
                from documents.models import Document, DocumentVersion
                Document.objects.all().delete()
                DocumentVersion.objects.all().delete()
            except Exception:
                pass
            try:
                from notifications.models import Notification, AutomationRule, NotificationTemplate, ApprovalWorkflow
                Notification.objects.all().delete()
                AutomationRule.objects.all().delete()
                NotificationTemplate.objects.all().delete()
                ApprovalWorkflow.objects.all().delete()
            except Exception:
                pass

        random.seed(42)
        today = timezone.localdate()

        # --- SaaS super admin ---
        super_admin, _ = User.objects.get_or_create(
            email="admin@aischool.in",
            defaults={
                "first_name": "Platform",
                "last_name": "Admin",
                "role": "super_admin",
                "is_staff": True,
                "is_superuser": True,
                "is_active": True,
            },
        )
        if not super_admin.password or super_admin.password.startswith("!"):
            super_admin.set_password("admin123")
            super_admin.save()
        self.stdout.write(f"Super admin: {super_admin.email} / admin123")

        # --- School (tenant) ---
        school, created = School.objects.get_or_create(
            code="greenwood",
            defaults={
                "name": "Greenwood International School",
                "legal_name": "Greenwood Educational Trust",
                "address_line1": "MG Road, Indiranagar",
                "city": "Bengaluru",
                "state": "Karnataka",
                "pincode": "560038",
                "country": "India",
                "phone": "+91 80 2345 6789",
                "email": "office@greenwood.edu.in",
                "website": "https://greenwood.edu.in",
                "affiliation": "CBSE",
                "udise_code": "29201045678",
                "plan": "growth",
                "status": "active",
                "max_students": 1500,
                "max_users": 100,
                "subscription_started": today - timedelta(days=180),
                "subscription_renews": today + timedelta(days=185),
            },
        )
        self.stdout.write(f"School: {school.name}")

        # Academic year
        ay, _ = AcademicYear.objects.get_or_create(
            school=school, name=f"{today.year}-{today.year+1}",
            defaults={"start_date": date(today.year, 6, 1), "end_date": date(today.year + 1, 5, 31), "is_current": True},
        )

        # Branch
        branch, _ = Branch.objects.get_or_create(
            school=school, code="main",
            defaults={"name": "Main Campus", "address_line1": "MG Road, Indiranagar", "city": "Bengaluru", "state": "Karnataka", "is_head_office": True},
        )

        # --- Classes, sections, subjects ---
        classes = []
        sections_by_class = {}
        for i, cn in enumerate(CLASS_NAMES):
            c, _ = Class.objects.get_or_create(school=school, name=cn, defaults={"order": i + 6})
            classes.append(c)
            sections_by_class[c] = []
            for sname in SECTION_LETTERS:
                sec, _ = Section.objects.get_or_create(class_obj=c, name=sname, defaults={"capacity": 40})
                sections_by_class[c].append(sec)

        subjects = []
        for sn in SUBJECTS:
            s, _ = Subject.objects.get_or_create(school=school, name=sn, defaults={"code": sn.upper()[:4], "is_compulsory": True})
            subjects.append(s)
            for c in classes:
                SubjectClass.objects.get_or_create(subject=s, class_obj=c, defaults={"full_marks": 100, "pass_marks": 33})

        # --- Periods ---
        PERIODS = [("Period 1", 1, "08:00", "08:45"), ("Period 2", 2, "08:45", "09:30"), ("Period 3", 3, "09:30", "10:15"), ("Break", 4, "10:15", "10:30"), ("Period 4", 5, "10:30", "11:15"), ("Period 5", 6, "11:15", "12:00"), ("Lunch", 7, "12:00", "12:45"), ("Period 6", 8, "12:45", "13:30"), ("Period 7", 9, "13:30", "14:15"), ("Period 8", 10, "14:15", "15:00")]
        for name, order, start, end in PERIODS:
            Period.objects.get_or_create(school=school, name=name, defaults={"order": order, "start_time": start, "end_time": end, "is_break": "Break" in name or "Lunch" in name})

        # --- Departments, designations ---
        DEPTS = [("Mathematics", True), ("Science", True), ("Languages", True), ("Social Science", True), ("Computer Science", True), ("Administration", False), ("Accounts", False), ("Transport", False), ("Security", False)]
        dept_objs = {}
        for dname, is_teaching in DEPTS:
            d, _ = Department.objects.get_or_create(school=school, name=dname, defaults={"code": dname.upper()[:4]})
            dept_objs[dname] = d
        DESIG = [("Principal", 1), ("Vice Principal", 2), ("Senior Teacher", 3), ("Teacher", 4), ("Accountant", 5), ("Clerk", 6), ("Driver", 7), ("Security Guard", 8)]
        desig_objs = {}
        for dname, lvl in DESIG:
            d, _ = Designation.objects.get_or_create(school=school, name=dname, defaults={"level": lvl})
            desig_objs[dname] = d

        # --- Employees (teachers + staff) ---
        # Create the principal user first so we can link
        principal_user, _ = User.objects.get_or_create(
            email="principal@greenwood.edu.in",
            defaults={"first_name": "Anita", "last_name": "Sharma", "role": "principal", "school": school, "phone": "+91 99860 11111", "is_active": True},
        )
        if not principal_user.password or principal_user.password.startswith("!"):
            principal_user.set_password("principal123")
            principal_user.save()

        vp_user, _ = User.objects.get_or_create(
            email="vp@greenwood.edu.in",
            defaults={"first_name": "Rajesh", "last_name": "Verma", "role": "vice_principal", "school": school, "is_active": True},
        )
        if not vp_user.password or vp_user.password.startswith("!"):
            vp_user.set_password("vp123")
            vp_user.save()

        acc_user, _ = User.objects.get_or_create(
            email="accounts@greenwood.edu.in",
            defaults={"first_name": "Meena", "last_name": "Patel", "role": "accountant", "school": school, "is_active": True},
        )
        if not acc_user.password or acc_user.password.startswith("!"):
            acc_user.set_password("accounts123")
            acc_user.save()

        adm_user, _ = User.objects.get_or_create(
            email="admissions@greenwood.edu.in",
            defaults={"first_name": "Sunil", "last_name": "Reddy", "role": "admission_manager", "school": school, "is_active": True},
        )
        if not adm_user.password or adm_user.password.startswith("!"):
            adm_user.set_password("admissions123")
            adm_user.save()

        hr_user, _ = User.objects.get_or_create(
            email="hr@greenwood.edu.in",
            defaults={"first_name": "Deepa", "last_name": "Iyer", "role": "hr_manager", "school": school, "is_active": True},
        )
        if not hr_user.password or hr_user.password.startswith("!"):
            hr_user.set_password("hr123")
            hr_user.save()

        trans_user, _ = User.objects.get_or_create(
            email="transport@greenwood.edu.in",
            defaults={"first_name": "Manoj", "last_name": "Nair", "role": "transport_manager", "school": school, "is_active": True},
        )
        if not trans_user.password or trans_user.password.startswith("!"):
            trans_user.set_password("transport123")
            trans_user.save()

        sec_user, _ = User.objects.get_or_create(
            email="security@greenwood.edu.in",
            defaults={"first_name": "Kiran", "last_name": "Bose", "role": "security_officer", "school": school, "is_active": True},
        )
        if not sec_user.password or sec_user.password.startswith("!"):
            sec_user.set_password("security123")
            sec_user.save()

        # 10 teacher employees
        teachers = []
        for i in range(10):
            first = random.choice(FIRST_NAMES_M)
            last = random.choice(LAST_NAMES)
            email = f"teacher{i+1}@greenwood.edu.in"
            tu, _ = User.objects.get_or_create(
                email=email,
                defaults={"first_name": first, "last_name": last, "role": "teacher", "school": school, "is_active": True},
            )
            if not tu.password or tu.password.startswith("!"):
                tu.set_password("teacher123")
                tu.save()
            emp, _ = Employee.objects.get_or_create(
                school=school, employee_id=f"TCH-{i+1:03d}",
                defaults={
                    "user": tu, "first_name": first, "last_name": last,
                    "designation": desig_objs.get("Senior Teacher" if i < 4 else "Teacher"),
                    "department": dept_objs.get(random.choice(["Mathematics", "Science", "Languages", "Social Science", "Computer Science"])),
                    "joining_date": today - timedelta(days=random.randint(120, 1800)),
                    "gender": "M" if i % 2 == 0 else "F",
                    "qualification": random.choice(["B.Ed", "M.Sc, B.Ed", "M.A, B.Ed", "B.Tech, B.Ed"]),
                    "experience_years": random.randint(2, 20),
                    "employment_type": "permanent",
                    "phone": f"+91 9986{random.randint(100000, 999999)}",
                    "email": email,
                    "status": "active",
                    "is_teacher": True,
                    "subjects": ", ".join(random.sample(SUBJECTS, 2)),
                },
            )
            teachers.append(emp)
            # Salary structure
            basic = _d(random.randint(25000, 45000))
            ss, _ = SalaryStructure.objects.get_or_create(employee=emp, defaults={
                "basic": basic, "hra": basic * Decimal("0.4"), "da": basic * Decimal("0.1"),
                "transport_allowance": _d(2000), "medical_allowance": _d(1500), "special_allowance": _d(3000),
                "pf_deduction": basic * Decimal("0.12"), "esi_deduction": _d(500), "tax_deduction": _d(2000),
                "effective_from": today - timedelta(days=180),
            })

        # Non-teaching staff
        for i, (role, dept, desig, base_sal) in enumerate([
            ("staff", "Administration", "Clerk", 18000),
            ("staff", "Accounts", "Accountant", 28000),
            ("staff", "Transport", "Driver", 15000),
            ("staff", "Security", "Security Guard", 14000),
            ("staff", "Administration", "Clerk", 16000),
        ]):
            first = random.choice(FIRST_NAMES_M)
            last = random.choice(LAST_NAMES)
            email = f"staff{i+1}@greenwood.edu.in"
            emp, _ = Employee.objects.get_or_create(
                school=school, employee_id=f"STF-{i+1:03d}",
                defaults={
                    "first_name": first, "last_name": last,
                    "designation": desig_objs.get(desig),
                    "department": dept_objs.get(dept),
                    "joining_date": today - timedelta(days=random.randint(180, 2000)),
                    "gender": "M",
                    "qualification": "Graduate",
                    "experience_years": random.randint(2, 15),
                    "employment_type": "permanent",
                    "phone": f"+91 9986{random.randint(100000, 999999)}",
                    "email": email,
                    "status": "active",
                    "is_teacher": False,
                },
            )
            basic = _d(base_sal)
            SalaryStructure.objects.get_or_create(employee=emp, defaults={
                "basic": basic, "hra": basic * Decimal("0.3"), "da": basic * Decimal("0.1"),
                "transport_allowance": _d(1500), "medical_allowance": _d(1000), "special_allowance": _d(1000),
                "pf_deduction": basic * Decimal("0.12"), "esi_deduction": _d(300), "tax_deduction": _d(0),
                "effective_from": today - timedelta(days=180),
            })

        # --- Students ---
        students = []
        guardians = []
        guardian_user_to_link = []
        for i in range(50):
            first = random.choice(FIRST_NAMES_M)
            last = random.choice(LAST_NAMES)
            cls = random.choice(classes)
            sec = random.choice(sections_by_class[cls])
            adm_no = f"GWS{1000 + i}"
            # Student user
            s_user = None
            if i < 5:  # First 5 students get their own login
                s_user, _ = User.objects.get_or_create(
                    email=f"student{i+1}@greenwood.edu.in",
                    defaults={"first_name": first, "last_name": last, "role": "student", "school": school, "is_active": True},
                )
                if not s_user.password or s_user.password.startswith("!"):
                    s_user.set_password("student123")
                    s_user.save()
            student = Student.objects.create(
                school=school, branch=branch, admission_number=adm_no,
                first_name=first, last_name=last, gender="M" if i % 2 == 0 else "F",
                date_of_birth=date(today.year - 12 - (i % 3), random.randint(1, 12), random.randint(1, 28)),
                admission_date=today - timedelta(days=random.randint(30, 1800)),
                class_obj=cls, section=sec, roll_number=str(i + 1),
                blood_group=random.choice(["A+", "B+", "O+", "AB+"]),
                address_line1=f"{random.randint(1, 200)}, Indiranagar",
                city="Bengaluru", state="Karnataka", pincode="560038",
                emergency_contact_name=f"{first}'s Parent",
                emergency_contact_phone=f"+91 9986{random.randint(100000, 999999)}",
                previous_school=random.choice(["Little Stars Pre-School", "Sunshine Academy", "Bright Future School", ""]),
                status="active", academic_year=ay, linked_user=s_user,
            )
            students.append(student)
            # Guardian (parent) - first 5 also get parent logins
            gname = random.choice(FIRST_NAMES_M) + " " + last
            g_user = None
            if i < 5:
                g_user, _ = User.objects.get_or_create(
                    email=f"parent{i+1}@greenwood.edu.in",
                    defaults={"first_name": gname.split()[0], "last_name": last, "role": "parent", "school": school, "is_active": True},
                )
                if not g_user.password or g_user.password.startswith("!"):
                    g_user.set_password("parent123")
                    g_user.save()
            guardian = Guardian.objects.create(
                student=student, name=gname, relation="father",
                phone=f"+91 9986{random.randint(100000, 999999)}", email=f"parent{i+1}@example.com",
                occupation=random.choice(["Engineer", "Doctor", "Business", "Teacher", "Govt Employee", "Banker"]),
                annual_income=_d(random.randint(400000, 2000000)),
                address_line1=student.address_line1, city="Bengaluru",
                is_primary=True, linked_user=g_user,
            )
            guardians.append(guardian)

        # Class teacher assignments (homeroom)
        for c in classes:
            for sec in sections_by_class[c]:
                if teachers:
                    sec.class_teacher = random.choice(teachers).user
                    sec.save()

        # Subject-teacher mappings + timetable (sample)
        period_objs = list(Period.objects.filter(school=school).order_by("order"))
        for c in classes:
            for sec in sections_by_class[c]:
                for subj in random.sample(subjects, 5):
                    t = random.choice(teachers)
                    SubjectTeacher.objects.get_or_create(subject=subj, class_obj=c, section=sec, academic_year=ay, defaults={"teacher": t.user, "is_active": True})
                # Build a 6-day timetable
                for day in ["mon", "tue", "wed", "thu", "fri", "sat"]:
                    for p in period_objs:
                        if p.is_break:
                            continue
                        subj = random.choice(subjects)
                        st = SubjectTeacher.objects.filter(class_obj=c, section=sec, subject=subj).first()
                        Timetable.objects.create(class_obj=c, section=sec, day_of_week=day, period=p, subject=subj, teacher=st.teacher if st else None, room=f"{c.name[:2]}{sec.name}-{p.order}", academic_year=ay)

        # --- Fee structure ---
        for c in classes:
            FeeStructure.objects.create(
                school=school, class_obj=c, academic_year=ay,
                admission_fee=_d(25000), tuition_fee=_d(45000), exam_fee=_d(2000),
                library_fee=_d(1000), lab_fee=_d(1500), activity_fee=_d(2500),
                transport_fee=_d(12000), hostel_fee=_d(0), late_fee_per_day=_d(50),
            )

        # --- Fee invoices + payments ---
        for s in students:
            fs = FeeStructure.objects.filter(school=school, class_obj=s.class_obj).order_by("-created_at").first()
            if not fs:
                continue
            total = fs.total_annual
            paid = total * Decimal("0.6") if random.random() > 0.3 else total * Decimal("1.0")
            inv_no = f"INV-GWS-{s.admission_number}"
            inv = FeeInvoice.objects.create(
                school=school, student=s, invoice_number=inv_no,
                academic_year=ay, issue_date=today - timedelta(days=random.randint(20, 60)),
                due_date=today + timedelta(days=random.randint(0, 30)),
                admission_fee=fs.admission_fee, tuition_fee=fs.tuition_fee, exam_fee=fs.exam_fee,
                library_fee=fs.library_fee, lab_fee=fs.lab_fee, activity_fee=fs.activity_fee,
                transport_fee=fs.transport_fee, hostel_fee=fs.hostel_fee,
                status="issued",
            )
            if paid >= inv.total_amount:
                inv.status = "paid"
            elif paid > 0:
                inv.status = "partial"
            else:
                inv.status = "issued"
            inv.save()
            # Some invoices overdue
            if inv.balance > 0 and inv.due_date < today:
                inv.status = "overdue"
                inv.save()
            if paid > 0:
                FeePayment.objects.create(
                    invoice=inv, amount=paid,
                    payment_mode=random.choice(["upi", "cash", "bank", "card"]),
                    reference_no=f"PAY-{random.randint(10000, 99999)}",
                    payment_date=inv.issue_date + timedelta(days=random.randint(1, 15)),
                    received_by=acc_user,
                )

        # --- Attendance for past 30 days ---
        att_status_choices = ["present", "present", "present", "present", "absent", "late", "leave"]
        for d_off in range(30):
            d = today - timedelta(days=d_off)
            if d.weekday() >= 5:
                continue
            for s in students:
                status = random.choice(att_status_choices)
                Attendance.objects.get_or_create(
                    student=s, date=d, period=None,
                    defaults={"status": status, "marked_by": principal_user, "source": "manual"},
                )

        # Attendance summaries (current month)
        for s in students:
            month_att = Attendance.objects.filter(student=s, date__month=today.month, date__year=today.year)
            working = month_att.count()
            if not working:
                continue
            present = month_att.filter(status="present").count()
            absent = month_att.filter(status="absent").count()
            late = month_att.filter(status="late").count()
            leave = month_att.filter(status="leave").count()
            pct = (present / working * 100) if working else 0
            AttendanceSummary.objects.update_or_create(
                student=s, year=today.year, month=today.month,
                defaults={"working_days": working, "present_days": present, "absent_days": absent, "late_days": late, "leave_days": leave, "attendance_pct": _d(round(pct, 2)), "risk_flag": pct < 75},
            )

        # --- Staff attendance (today) ---
        for emp in Employee.objects.filter(school=school, status="active"):
            StaffAttendance.objects.get_or_create(
                employee=emp, date=today,
                defaults={"status": "present" if random.random() > 0.1 else "leave", "source": "manual"},
            )

        # --- Exams + marks ---
        for exam_type, exam_name in [("unit_test", "Unit Test 1"), ("half_yearly", "Half-Yearly Exam")]:
            exam = Exam.objects.create(
                school=school, name=exam_name, exam_type=exam_type, academic_year=ay,
                class_obj=classes[2], start_date=today - timedelta(days=random.randint(15, 60)),
                is_published=True,
            )
            for subj in subjects[:6]:
                ExamSubject.objects.create(exam=exam, subject=subj, max_marks=100, pass_marks=33, exam_date=exam.start_date)
                for s in Student.objects.filter(class_obj=classes[2]):
                    score = random.randint(25, 100) if random.random() > 0.05 else None
                    if score is not None:
                        Mark.objects.create(student=s, exam=exam, subject=subj, marks_obtained=_d(score), grade=_grade(score, 100), entered_by=principal_user)

        # --- Homework ---
        for c in classes[:3]:
            sec = sections_by_class[c][0]
            for subj in random.sample(subjects, 3):
                Homework.objects.create(
                    class_obj=c, section=sec, subject=subj, teacher=random.choice(teachers).user,
                    title=f"Chapter on {subj} - Exercises", description="Complete exercises 1-10 from textbook.",
                    assigned_on=today - timedelta(days=2), due_date=today + timedelta(days=3), is_completed=False,
                )

        # --- Leave applications ---
        for i in range(8):
            s = random.choice(students)
            LeaveApplication.objects.create(
                school=school, applicant_type="student", student=s,
                from_date=today - timedelta(days=random.randint(1, 10)), to_date=today - timedelta(days=random.randint(0, 5)),
                reason=random.choice(["Fever", "Family function", "Out of station", "Medical"]),
                status=random.choice(["approved", "pending", "rejected"]),
            )

        # --- Expenses ---
        for i in range(20):
            Expense.objects.create(
                school=school, category=random.choice(EXPENSE_CATS),
                amount=_d(random.randint(5000, 50000)),
                date=today - timedelta(days=random.randint(0, 29)),
                description=f"{random.choice(EXPENSE_CATS).title()} - vendor invoice",
                vendor=f"Vendor {chr(65 + (i % 26))}",
                created_by=acc_user,
            )

        # --- Budget ---
        for cat in EXPENSE_CATS:
            Budget.objects.create(school=school, academic_year=ay, category=cat, amount=_d(random.randint(100000, 800000)))

        # --- Admission enquiries ---
        SOURCES = ["website", "walk_in", "phone", "whatsapp", "referral", "social"]
        for i in range(35):
            first = random.choice(FIRST_NAMES_M); last = random.choice(LAST_NAMES)
            status = random.choices(["new", "contacted", "follow_up", "application", "test", "offered", "admitted", "lost"], weights=[3, 5, 5, 4, 2, 2, 3, 2])[0]
            enq = Enquiry.objects.create(
                school=school, student_first_name=first, student_last_name=last,
                parent_name=random.choice(FIRST_NAMES_M) + " " + last,
                parent_phone=f"+91 9986{random.randint(100000, 999999)}",
                parent_email=f"enq{i}@example.com",
                class_applying=random.choice(classes), academic_year=ay,
                source=random.choice(SOURCES), status=status,
                notes=random.choice(["Wants admission for next year", "Sibling of existing student", "Sports quota", "Transport needed"]),
                assigned_to=adm_user,
            )
            # Followups
            for _ in range(random.randint(0, 3)):
                Followup.objects.create(
                    enquiry=enq, mode=random.choice(["call", "whatsapp", "visit", "email"]),
                    notes=random.choice(["Discussed fee structure", "Asked for documents", "Scheduled campus visit", "Sent admission form"]),
                    outcome=random.choice(["Will revert", "Interested", "Need to consult family", ""]),
                    done_by=adm_user,
                )

        # --- Transport ---
        drivers = []
        for i in range(3):
            d = Driver.objects.create(
                school=school, name=f"Driver {i+1}", phone=f"+91 9986{random.randint(100000, 999999)}",
                license_number=f"KA01{i:08d}", license_expiry=today + timedelta(days=365),
                address="Bengaluru", is_active=True,
            )
            drivers.append(d)
        buses = []
        for i in range(3):
            b = Bus.objects.create(
                school=school, registration_number=f"KA01 ME {1000+i}",
                model="Tata Starbus", capacity=40,
                insurance_expiry=today + timedelta(days=200), permit_expiry=today + timedelta(days=300), fitness_expiry=today + timedelta(days=180),
                is_active=True,
            )
            buses.append(b)
        routes = []
        for i, name in enumerate(["Route 1 - Indiranagar", "Route 2 - Whitefield", "Route 3 - Jayanagar"]):
            r = Route.objects.create(
                school=school, name=name, bus=buses[i], driver=drivers[i],
                distance_km=_d(random.randint(8, 25)), estimated_duration_min=random.randint(45, 90),
                start_time="07:00", end_time="08:00", is_active=True,
            )
            routes.append(r)
            for j in range(5):
                RouteStop.objects.create(route=r, name=f"Stop {j+1} - {name.split(' - ')[1]}", order=j, arrival_time=f"07:{j:02d}")
            # Allocate some students
            for s in random.sample(students, 8):
                StudentRouteAllocation.objects.create(student=s, route=r, fee_amount=_d(12000), academic_year=ay.name, is_active=True)
            # Today's trip
            Trip.objects.create(route=r, direction="pickup", trip_date=today, status=random.choice(["completed", "running", "delayed", "scheduled"]))

        # --- Cameras + alerts ---
        camera_locs = ["Main Gate", "Corridor 1", "Corridor 2", "Library", "Lab Block", "Playground", "Canteen", "Parking"]
        for i, loc in enumerate(camera_locs):
            Camera.objects.create(
                school=school, name=f"Cam-{i+1}", location=loc,
                stream_url=f"rtsp://camera/{i+1}/stream",
                status="online" if random.random() > 0.15 else "offline",
                last_heartbeat=timezone.now() - timedelta(minutes=random.randint(1, 60)),
                is_recording=True,
            )
        for _ in range(10):
            cam = random.choice(Camera.objects.filter(school=school))
            CameraAlert.objects.create(
                camera=cam, alert_type=random.choice([c[0] for c in CameraAlert.AlertType.choices]),
                timestamp=timezone.now() - timedelta(hours=random.randint(1, 48)),
                confidence=_d(round(random.uniform(0.6, 0.95), 2)),
                reviewed=random.random() > 0.6,
            )

        # --- Incidents ---
        for i in range(5):
            Incident.objects.create(
                school=school, category=random.choice([c[0] for c in Incident.Category.choices]),
                severity=random.choice([s[0] for s in Incident.Severity.choices]),
                location=random.choice(camera_locs), incident_date=today - timedelta(days=random.randint(0, 15)),
                description=random.choice(["Minor injury during play", "Unauthorized visitor at gate", "Glass breakage in lab", "Bus delayed beyond 30 min", "Student reported missing wallet"]),
                assigned_to=sec_user, status=random.choice(["open", "investigating", "resolved", "closed"]),
                parent_notified=random.random() > 0.5,
            )

        EmergencyContact.objects.create(school=school, name="Local Hospital", role="Medical", phone="108", priority=1)
        EmergencyContact.objects.create(school=school, name="Fire Station", role="Fire", phone="101", priority=2)
        EmergencyContact.objects.create(school=school, name="Police Station", role="Police", phone="100", priority=3)

        # --- Payroll for current month (pre-built payslips) ---
        run, _ = PayrollRun.objects.get_or_create(
            school=school, month=today.month, year=today.year,
            defaults={"status": "completed", "total_amount": _d(0), "payslip_count": 0, "processed_by": hr_user, "processed_on": timezone.now()},
        )
        if Payslip.objects.filter(school=school, month=today.month, year=today.year).count() == 0:
            total_pay = Decimal(0)
            count = 0
            for emp in Employee.objects.filter(school=school, status="active"):
                ss = getattr(emp, "salary_structure", None)
                if not ss:
                    continue
                Payslip.objects.create(
                    school=school, employee=emp, month=today.month, year=today.year,
                    basic=ss.basic, hra=ss.hra, da=ss.da, transport_allowance=ss.transport_allowance,
                    medical_allowance=ss.medical_allowance, special_allowance=ss.special_allowance,
                    pf_deduction=ss.pf_deduction, esi_deduction=ss.esi_deduction, tax_deduction=ss.tax_deduction,
                    status="approved",
                )
                total_pay += ss.net
                count += 1
            run.total_amount = total_pay
            run.payslip_count = count
            run.save()

        # --- SaaS subscription invoice for the school ---
        from saas_admin.models import SubscriptionInvoice
        SubscriptionInvoice.objects.create(
            school=school, invoice_number=f"SaaS-INV-{school.code.upper()}-001",
            issue_date=today - timedelta(days=15), due_date=today + timedelta(days=15),
            period_start=today.replace(day=1), period_end=(today.replace(day=1) + timedelta(days=30) - timedelta(days=1)),
            plan_name="Growth", amount=_d(14999), gst_amount=_d(2699), total_amount=_d(17698),
            status="paid", paid_on=today - timedelta(days=10), payment_reference="RZPX12345",
        )

        # --- Support ticket ---
        from saas_admin.models import SupportTicket
        SupportTicket.objects.create(school=school, raised_by=principal_user, subject="Need help with import", description="Trying to import students from CSV — need guidance on column mapping.", category="Technical", priority="medium", status="open", assigned_to=super_admin)

        # --- Library books ---
        from library.models import Book, BookIssue
        book_titles = [
            ("The Adventures of Tom Sawyer", "Mark Twain", "Fiction"), ("Wings of Fire", "A.P.J. Abdul Kalam", "Biography"),
            ("Panchatantra Tales", "Vishnu Sharma", "Children"), ("A Brief History of Time", "Stephen Hawking", "Science"),
            ("The Jungle Book", "Rudyard Kipling", "Fiction"), ("Mathematics for Class 8", "R.S. Aggarwal", "Textbook"),
            ("NCERT Science Class 9", "NCERT", "Textbook"), ("Indian Constitution", "D.D. Basu", "Reference"),
            ("Wings of Fire 2", "A.P.J. Abdul Kalam", "Biography"), ("Discovery of India", "Jawaharlal Nehru", "History"),
            ("Malgudi Days", "R.K. Narayan", "Fiction"), ("The Discovery of India", "Jawaharlal Nehru", "History"),
            ("Programming in Python", "Guido van Rossum", "Computer Science"), ("Arihant General Knowledge", "Arihant", "Reference"),
        ]
        for i, (title, author, cat) in enumerate(book_titles):
            Book.objects.create(
                school=school, title=title, author=author, publisher=random.choice(["Penguin", "Rupa", "Oxford", "NCERT", "Arihant"]),
                isbn=f"978{random.randint(1000000000, 9999999999)}", category=cat, accession_number=f"BK-{i+1:04d}",
                edition="1st", year=random.randint(2000, 2024), total_copies=random.randint(2, 8), available_copies=random.randint(1, 5),
                is_active=True,
            )
        # Some issues
        for s in random.sample(students, 12):
            b = random.choice(Book.objects.filter(school=school, available_copies__gt=0))
            issue_date = today - timedelta(days=random.randint(0, 20))
            BookIssue.objects.create(book=b, issued_to_student=s, issue_date=issue_date, due_date=issue_date + timedelta(days=14), issued_by=acc_user, status="issued")
            b.available_copies = max(0, b.available_copies - 1)
            b.save()
        # Some overdue
        for s in random.sample(students, 4):
            b = random.choice(Book.objects.filter(school=school, available_copies__gt=0))
            issue_date = today - timedelta(days=30)
            BookIssue.objects.create(book=b, issued_to_student=s, issue_date=issue_date, due_date=issue_date + timedelta(days=14), issued_by=acc_user, status="overdue")
            b.available_copies = max(0, b.available_copies - 1)
            b.save()

        # --- Documents ---
        from documents.models import Document
        doc_samples = [
            ("Annual Academic Calendar 2026-27", "circular", "v1.2"),
            ("School Safety Policy", "policy", "v3.0"),
            ("Fee Structure Document 2026-27", "financial", "v1.0"),
            ("Fire Safety Certificate", "compliance", "v1.0"),
            ("Building Safety Certificate", "compliance", "v2.0"),
            ("Water Quality Test Report", "compliance", "v1.0"),
            ("Transport Permit (RTO)", "compliance", "v1.0"),
            ("Staff Code of Conduct", "policy", "v2.1"),
            ("Parent-Teacher Meeting Notice", "circular", "v1.0"),
            ("Mid-term Exam Schedule", "exam", "v1.0"),
            ("CBSE Affiliation Certificate", "compliance", "v1.0"),
            ("Annual Audit Report FY24-25", "financial", "v1.0"),
        ]
        for title, cat, ver in doc_samples:
            Document.objects.create(
                school=school, category=cat, title=title, description=f"{title} — uploaded by school office.",
                version=ver, expires_on=today + timedelta(days=random.randint(30, 365)) if "compliance" in cat else None,
                uploaded_by=acc_user, is_active=True,
            )

        # --- Notifications & Approvals ---
        from notifications.models import Notification, AutomationRule, ApprovalWorkflow, NotificationTemplate
        NotificationTemplate.objects.create(school=school, name="Absentee SMS to Parent", channel="sms", body="Dear Parent, your child {student_name} was marked absent on {date}. Please contact school.")
        NotificationTemplate.objects.create(school=school, name="Fee Due Reminder", channel="email", subject="Fee Payment Reminder", body="Dear Parent, fee invoice {invoice_no} for ₹{amount} is due on {due_date}.")
        NotificationTemplate.objects.create(school=school, name="Bus Delay Alert", channel="push", body="Bus on route {route} is delayed. Expected arrival: {eta}.")
        # Automation rules
        for trig, tgt in [("student_absent", "parent"), ("fee_due", "parent"), ("fee_received", "parent"), ("camera_offline", "security_admin"), ("bus_delayed", "parent"), ("exam_approaching", "parent")]:
            AutomationRule.objects.create(school=school, name=f"{trig.title()} → {tgt}", trigger=trig, target=tgt, is_active=True)
        # Sample notifications
        for _ in range(8):
            Notification.objects.create(
                school=school, recipient=acc_user, recipient_label=f"parent of {random.choice(students).full_name}",
                channel=random.choice(["in_app", "email", "sms", "push"]),
                subject=random.choice(["Absentee Alert", "Fee Reminder", "Bus Delay", "Exam Approaching"]),
                body="Notification body. Please take appropriate action.",
                delivery_status=random.choice(["sent", "delivered", "failed"]),
            )
        # Pending approvals
        for _ in range(6):
            ApprovalWorkflow.objects.create(
                school=school, workflow_type=random.choice([c[0] for c in ApprovalWorkflow._meta.get_field("workflow_type").choices]),
                target_id=str(random.randint(1, 1000)),
                requested_by=random.choice([acc_user, adm_user, trans_user, hr_user]),
                description=random.choice([
                    "Approve fee concession of 25% for student",
                    "Approve leave request from teacher",
                    "Approve vendor registration",
                    "Approve maintenance request for classroom",
                    "Approve refund of caution deposit",
                    "Approve student transfer to another section",
                    "Approve timetable change for Grade 8B",
                ]),
                status="pending",
                escalation_due=timezone.now() + timedelta(days=random.randint(1, 7)),
            )

        # --- LMS (Digital Learning) ---
        from lms.models import Course, LearningModule, LessonResource, CourseEnrollment, Quiz, QuizQuestion, Assignment
        lms_subjects = ["Mathematics", "Science", "English", "Hindi", "Computer Science", "Social Science"]
        for sn in lms_subjects:
            s_obj = next((s for s in subjects if s.name == sn), None)
            c_obj = classes[0] if classes else None
            if not (s_obj and c_obj):
                continue
            course = Course.objects.create(
                school=school, title=f"{sn} Foundations",
                description=f"Comprehensive {sn} course for {c_obj.name} students.",
                subject=s_obj, class_obj=c_obj, instructor=random.choice(teachers).user,
                is_published=True,
            )
            # Modules
            for m in range(1, 4):
                module = LearningModule.objects.create(course=course, title=f"Chapter {m}: {sn} basics {m}", order=m)
                LessonResource.objects.create(module=module, title=f"Lecture {m}.1 video", resource_type="video", url="https://example.com/video", duration_min=random.randint(15, 45), is_reviewed=True, uploaded_by=course.instructor)
                LessonResource.objects.create(module=module, title=f"Notes {m}", resource_type="notes", text_content=f"Detailed notes for {sn} chapter {m}.", is_reviewed=True, uploaded_by=course.instructor)
            # Enroll first 8 students
            for s in students[:8]:
                CourseEnrollment.objects.create(course=course, student=s, is_active=True)
            # Quiz with 3 MCQs
            quiz = Quiz.objects.create(course=course, title=f"{sn} Quiz 1", total_marks=3, pass_marks=2, is_published=True)
            for qn in range(1, 4):
                QuizQuestion.objects.create(
                    quiz=quiz, question_text=f"Question {qn} about {sn}?",
                    option_a="Option A", option_b="Option B", option_c="Option C", option_d="Option D",
                    correct_option=random.choice(["A","B","C","D"]), marks=1,
                )
            # Assignment
            Assignment.objects.create(course=course, title=f"{sn} Assignment 1", description="Submit exercises 1-10.",
                                       assigned_on=today, due_date=today + timedelta(days=7), max_marks=50, created_by=course.instructor)

        # --- Lab management ---
        from lab.models import Laboratory, LabEquipment, Chemical, LabExperiment
        lab_specs = [
            ("Physics Lab", "physics", random.choice(teachers).user),
            ("Chemistry Lab", "chemistry", random.choice(teachers).user),
            ("Computer Lab", "computer", random.choice(teachers).user),
            ("Biology Lab", "biology", random.choice(teachers).user),
        ]
        for name, ltype, incharge in lab_specs:
            lab = Laboratory.objects.create(school=school, name=name, lab_type=ltype, building="Main Block", floor="Ground", capacity=30, in_charge=incharge, is_active=True)
            for e in range(3):
                LabEquipment.objects.create(lab=lab, name=f"{name} Equipment {e+1}", asset_code=f"{ltype[:2].upper()}-E{e+1}", quantity=random.randint(5, 15), working_qty=random.randint(3, 12), purchase_cost=_d(random.randint(5000, 50000)), is_consumable=False)
            if ltype == "chemistry":
                for c in ["Sodium Hydroxide", "Hydrochloric Acid", "Sulfuric Acid", "Ethanol", "Copper Sulphate"]:
                    Chemical.objects.create(lab=lab, name=c, cas_number=f"{random.randint(1000,9999)}-{random.randint(10,99)}-{random.randint(1,9)}", quantity_gm=_d(random.randint(100, 5000)), hazard_level=random.choice(["low","medium","high"]), storage_location="Cabinet A")
            for ex in range(3):
                LabExperiment.objects.create(lab=lab, name=f"{name} Experiment {ex+1}", class_obj=classes[0] if classes else None, scheduled_date=today - timedelta(days=random.randint(1, 30)), completed=bool(random.randint(0,1)), safety_notes="Standard safety protocols apply.")

        # --- Canteen ---
        from canteen.models import CanteenVendor, MenuItem, MealSubscription, CanteenSale, FoodWastageRecord, FoodComplaint
        vendor = CanteenVendor.objects.create(school=school, name="Greenwood Caterers", contact_person="Mr. Rao", phone="+91 99860 12345", gstin="29ABCDE1234F1Z5", rating=Decimal("4.2"), is_active=True)
        menu_items_data = [("Idli", "breakfast", 30, True), ("Dosa", "breakfast", 40, True), ("Veg Meals", "lunch", 60, True), ("Non-veg Meals", "lunch", 90, False), ("Samosa", "snacks", 15, True), ("Tea", "beverages", 10, True), ("Coffee", "beverages", 15, True), ("Veg Pulao", "lunch", 50, True)]
        menu_items = []
        for name, cat, price, veg in menu_items_data:
            mi = MenuItem.objects.create(school=school, name=name, category=cat, price=_d(price), is_veg=veg, calories=random.randint(100, 600), is_available=True)
            menu_items.append(mi)
        # 20 sales today
        for _ in range(20):
            CanteenSale.objects.create(school=school, date=today, menu_item=random.choice(menu_items), quantity=random.randint(1, 3), amount=_d(random.randint(30, 90)), payment_mode=random.choice(["cash","upi","card"]))
        # Wastage records
        for d in range(7):
            FoodWastageRecord.objects.create(school=school, date=today - timedelta(days=d), meal_type="lunch", prepared_qty=80, consumed_qty=random.randint(60, 80), wasted_qty=random.randint(0, 15), wasted_pct=Decimal(random.randint(0, 15)))
        FoodComplaint.objects.create(school=school, date=today - timedelta(days=2), complaint_text="Food was cold during lunch.", filed_by=acc_user, resolved=False)
        # 5 meal subscriptions
        for s in students[:5]:
            MealSubscription.objects.create(school=school, subscriber_type="student", student=s, plan="monthly", fee_amount=_d(1200), is_active=True)

        # --- Hostel ---
        from hostel.models import Hostel, HostelFloor, HostelRoom, HostelBedAllocation, HostelLeave, HostelVisitor, HostelComplaint, MessMenu
        hostel = Hostel.objects.create(school=school, name="Boys Hostel", building="Hostel Block", warden=hr_user, capacity=80, is_active=True)
        floor1 = HostelFloor.objects.create(hostel=hostel, name="Ground Floor", gender="M")
        for r in range(1, 11):
            room = HostelRoom.objects.create(hostel=hostel, floor=floor1, room_number=f"R{r:02d}", capacity=3, occupied=random.randint(0, 3), is_ac=False)
            # Allocate 1-2 students
            for _ in range(random.randint(0, 2)):
                try:
                    s = random.choice(students)
                    HostelBedAllocation.objects.create(room=room, student=s, bed_number=f"B{r}-{random.randint(1,3)}", allocated_on=today - timedelta(days=random.randint(30, 200)))
                except Exception:
                    pass
        for _ in range(3):
            s = random.choice(students)
            HostelLeave.objects.create(student=s, from_date=today - timedelta(days=random.randint(1, 5)), to_date=today + timedelta(days=random.randint(1, 3)), reason=random.choice(["Family function","Medical","Outing"]), status=random.choice(["pending","approved","rejected"]))
        HostelVisitor.objects.create(student=random.choice(students), visitor_name="Parent", relation="Father", phone="+91 99860 99999", visit_date=timezone.now() - timedelta(hours=2), approved_by=hr_user)
        for d in range(7):
            MessMenu.objects.create(hostel=hostel, date=today - timedelta(days=d), breakfast="Idli, Chutney, Sambar", lunch="Rice, Dal, Sabzi, Curd", snacks="Biscuits, Tea", dinner="Chapati, Paneer, Rice")
        HostelComplaint.objects.create(student=random.choice(students), category="room", description="Tap leakage in washroom.", status="open", created_at=timezone.now() - timedelta(days=1))

        # --- Procurement ---
        from procurement.models import Vendor, PurchaseRequisition, PurchaseOrder, PurchaseOrderItem, GoodsReceipt, VendorInvoice
        v1 = Vendor.objects.create(school=school, name="Stationery Hub", contact_person="Mr. Kumar", phone="+91 99000 11111", email="stationeryhub@example.com", gstin="29STATHUB1234F1Z5", category="Stationery", rating=Decimal("4.5"), on_time_delivery_pct=Decimal("95.0"), status="active", approved_by=principal_user)
        v2 = Vendor.objects.create(school=school, name="Lab Supplies Co", contact_person="Ms. Reddy", phone="+91 99000 22222", email="labsupplies@example.com", gstin="29LABSUP1234F1Z5", category="Lab Supplies", rating=Decimal("4.0"), on_time_delivery_pct=Decimal("88.0"), status="active", approved_by=principal_user)
        v3 = Vendor.objects.create(school=school, name="IT Hardware India", contact_person="Mr. Sharma", phone="+91 99000 33333", email="ithardware@example.com", gstin="29ITHW1234F1Z5", category="IT Hardware", rating=Decimal("4.2"), on_time_delivery_pct=Decimal("92.0"), status="active", approved_by=principal_user)
        # 3 POs
        for i, (v, items_list) in enumerate([(v1, [("Notebooks", 200, _d(45)), ("Pens", 500, _d(10))]), (v2, [("Test tubes", 100, _d(25))]), (v3, [("Laptops", 5, _d(45000))])]):
            po = PurchaseOrder.objects.create(school=school, po_number=f"PO-GWS-{1000+i}", vendor=v, order_date=today - timedelta(days=random.randint(5, 30)), expected_delivery=today + timedelta(days=random.randint(5, 15)), total_amount=sum(qty*rate for _, qty, rate in items_list), gst_amount=sum(qty*rate for _, qty, rate in items_list)*Decimal("0.18"), grand_total=sum(qty*rate for _, qty, rate in items_list)*Decimal("1.18"), status=random.choice(["issued","received"]), created_by=acc_user)
            for desc, qty, rate in items_list:
                PurchaseOrderItem.objects.create(po=po, description=desc, quantity=qty, unit="nos", rate=rate, amount=qty*rate)
            if po.status == "received":
                GoodsReceipt.objects.create(po=po, grn_number=f"GRN-{1000+i}", received_date=today, received_by=acc_user, invoice_number=f"VINV-{1000+i}", invoice_amount=po.grand_total)

        # --- Accounting ---
        from accounting.models import ChartOfAccount, JournalEntry, PaymentVoucher, ReceiptVoucher, BankTransaction, GSTFiling, AccountingExport
        coa = [
            ("1001","Cash in Hand","asset"),("1002","Bank - SBI","asset"),
            ("2001","Accounts Payable","liability"),("2002","GST Payable","liability"),
            ("3001","Capital","equity"),("4001","Tuition Fee Income","income"),("4002","Admission Fee Income","income"),
            ("5001","Salary Expense","expense"),("5002","Transport Expense","expense"),("5003","Utilities","expense"),("5004","Maintenance","expense"),
        ]
        coa_objs = []
        for code, name, type in coa:
            a = ChartOfAccount.objects.create(school=school, code=code, name=name, account_type=type, opening_balance=_d(random.randint(10000, 500000)))
            coa_objs.append(a)
        # 20 journal entries
        for i in range(20):
            entry = JournalEntry.objects.create(
                school=school, voucher_number=f"JV-{1000+i}", voucher_type=random.choice(["journal","payment","receipt","contra"]),
                entry_date=today - timedelta(days=random.randint(0, 30)),
                account=random.choice(coa_objs),
                description=f"Sample transaction {i+1}",
                debit=_d(random.randint(1000, 50000)) if random.random()>0.5 else Decimal(0),
                credit=_d(random.randint(1000, 50000)) if random.random()<=0.5 else Decimal(0),
                narration="Routine transaction",
                created_by=acc_user,
            )
        # Vouchers
        for i in range(10):
            PaymentVoucher.objects.create(school=school, voucher_number=f"PV-{1000+i}", payment_date=today - timedelta(days=i), payee=random.choice(["Vendor A","Vendor B","Vendor C"]), amount=_d(random.randint(5000, 50000)), payment_mode="bank", description="Routine payment", created_by=acc_user)
            ReceiptVoucher.objects.create(school=school, voucher_number=f"RV-{1000+i}", receipt_date=today - timedelta(days=i), payer=random.choice(["Parent of Student","Tuition Fee"]), amount=_d(random.randint(2000, 30000)), payment_mode=random.choice(["cash","upi","bank"]), description="Routine receipt", created_by=acc_user)
        # Bank transactions
        bal = Decimal(500000)
        for i in range(20):
            is_credit = random.random() > 0.4
            amt = _d(random.randint(1000, 50000))
            bal += amt if is_credit else -amt
            BankTransaction.objects.create(school=school, bank_account="SBI ****1234", transaction_date=today - timedelta(days=i), description="Transaction", amount=amt, is_credit=is_credit, balance_after=bal)
        # GST filing for current month
        GSTFiling.objects.create(school=school, period_month=today.month, period_year=today.year, return_type="GSTR3B", taxable_value=_d(2500000), output_gst=_d(450000), input_tax_credit=_d(280000), net_payable=_d(170000), is_filed=False)

        # --- Compliance ---
        from compliance.models import ComplianceRecord, ComplianceCalendarItem, Committee, Meeting, Inspection
        comps = [
            ("Fire Safety Certificate","fire","Karnataka Fire Services","FSC-2026-001", today - timedelta(days=300), today + timedelta(days=65)),
            ("Building Safety Certificate","building","BBMP","BSC-2026-005", today - timedelta(days=250), today + timedelta(days=115)),
            ("Sanitation Certificate","sanitation","Health Dept","SAN-2026-010", today - timedelta(days=100), today + timedelta(days=265)),
            ("Water Quality Certificate","water","KSPCB","WQC-2026-003", today - timedelta(days=60), today + timedelta(days=305)),
            ("CBSE Affiliation","affiliation","CBSE","CBSE-AFF-2026", today - timedelta(days=900), today + timedelta(days=450)),
        ]
        for name, cat, authority, cert_no, issued, valid in comps:
            ComplianceRecord.objects.create(school=school, category=cat, name=name, issuing_authority=authority, certificate_number=cert_no, issued_on=issued, valid_until=valid, uploaded_by=acc_user)
        # Calendar items
        for i in range(5):
            ComplianceCalendarItem.objects.create(school=school, title=f"Quarterly Compliance Audit Q{i+1}", due_date=today + timedelta(days=random.randint(-30, 90)), responsible_department=random.choice(["Administration","Accounts","Safety"]), assigned_to=acc_user, status=random.choice(["pending","completed"]))
        committee = Committee.objects.create(school=school, name="School Management Committee", purpose="Strategic oversight", chairperson=principal_user)
        Meeting.objects.create(committee=committee, title="Quarterly Review", date=today - timedelta(days=10), agenda="Review academic performance", minutes="Discussed student progress", resolutions="Approve next term plan", chaired_by=principal_user)
        Inspection.objects.create(school=school, inspection_type="internal", agency="Internal Audit Cell", conducted_on=today - timedelta(days=15), findings="Documentation gaps in fee receipts", corrective_actions="Implement digital receipts", is_resolved=False)

        # --- Surveys ---
        from surveys.models import Survey, SurveyQuestion, SurveyResponse, SurveyAnswer, Complaint, FeedbackTopic
        survey = Survey.objects.create(school=school, title="Parent Satisfaction Survey 2026", description="Annual parent feedback", survey_type="parent", is_anonymous=True, opens_on=today - timedelta(days=30), closes_on=today + timedelta(days=30), created_by=principal_user)
        for i, (qtext, qtype, opts, req) in enumerate([
            ("How satisfied are you with academics?", "rating", [], True),
            ("Rate the transport service", "rating", [], True),
            ("Are you happy with the canteen food?", "yesno", [], True),
            ("What improvements would you suggest?", "text", [], False),
            ("Which facilities need upgrade?", "mcq", ["Library","Sports","Canteen","Transport"], True),
        ]):
            SurveyQuestion.objects.create(survey=survey, question_text=qtext, question_type=qtype, options=opts, is_required=req, order=i)
        # 6 responses
        for _ in range(6):
            r = SurveyResponse.objects.create(survey=survey, respondent=None, respondent_label="Anonymous parent", submitted_at=timezone.now() - timedelta(days=random.randint(0, 20)), is_anonymous=True)
            for q in survey.questions.all():
                if q.question_type == "rating":
                    SurveyAnswer.objects.create(response=r, question=q, rating_value=random.randint(1, 5))
                elif q.question_type == "yesno":
                    SurveyAnswer.objects.create(response=r, question=q, bool_value=bool(random.randint(0,1)))
                elif q.question_type == "mcq":
                    SurveyAnswer.objects.create(response=r, question=q, choice_value=random.choice(q.options))
                else:
                    SurveyAnswer.objects.create(response=r, question=q, text_value="Sample feedback text.")
        # Complaints
        for _ in range(3):
            Complaint.objects.create(school=school, category=random.choice([c[0] for c in Complaint.Category.choices]), description=random.choice(["Bus was late by 30 minutes.","Canteen food quality needs improvement.","Teacher absenteeism is high."]), filed_by=None, filed_by_label="Anonymous parent", status=random.choice(["open","in_progress","resolved"]))
        FeedbackTopic.objects.create(survey_type="parent", topic="Transport delays", occurrence_count=8, sentiment_score=Decimal("-0.4"), suggested_action="Review bus routes and add buffer time.", last_seen=timezone.now())
        FeedbackTopic.objects.create(survey_type="parent", topic="Canteen food quality", occurrence_count=5, sentiment_score=Decimal("-0.2"), suggested_action="Review vendor contract and add menu feedback mechanism.", last_seen=timezone.now())

        # --- Website ---
        from website.models import WebsitePage, NewsArticle, Event, EventRegistration, WebsiteEnquiry, CampaignTracking
        WebsitePage.objects.create(school=school, page_type="home", slug="home", title="Greenwood International School — Home", body_html="<h1>Welcome to Greenwood</h1><p>One of Bengaluru's leading CBSE schools.</p>", seo_title="Greenwood International School Bengaluru", seo_description="CBSE school in Bengaluru with focus on holistic education.", seo_keywords="school, bengaluru, cbse, education", is_published=True, published_at=timezone.now())
        WebsitePage.objects.create(school=school, page_type="about", slug="about", title="About Us", body_html="<p>Founded in 1998, Greenwood is a CBSE-affiliated school in Bengaluru.</p>", is_published=True, published_at=timezone.now())
        WebsitePage.objects.create(school=school, page_type="admissions", slug="admissions", title="Admissions", body_html="<h2>Admissions Open for 2026-27</h2><p>Apply online or visit our campus.</p>", is_published=True, published_at=timezone.now())
        for _ in range(5):
            NewsArticle.objects.create(school=school, title=random.choice(["Annual day celebration","Sports meet winners","Science exhibition winners","Inter-school debate victory","Teacher's day celebration"]), body="Article body about the event.", author=principal_user, is_featured=bool(random.randint(0,1)), views=random.randint(50, 500))
        for _ in range(3):
            Event.objects.create(school=school, title=random.choice(["Annual Sports Day","Science Exhibition","Cultural Festival"]), category=random.choice([c[0] for c in Event.Category.choices]), start_date=today + timedelta(days=random.randint(7, 60)), end_date=today + timedelta(days=random.randint(8, 65)), venue="School Campus", description="Event description.", budget=_d(random.randint(50000, 200000)), is_public=True, requires_parent_consent=True)
        # 5 website enquiries (auto-convert to Enquiry CRM via API in production)
        for i in range(5):
            WebsiteEnquiry.objects.create(school=school, student_first_name=f"EnquiryStudent{i+1}", parent_name=f"Parent Enq {i+1}", parent_email=f"enq{i+1}@example.com", parent_phone=f"+91 9986{i+1}{random.randint(100000,999999)}", class_applying="Grade 6", source="website")
        CampaignTracking.objects.create(school=school, campaign_name="Google Ads - Admissions 2026", source="google", medium="cpc", landing_page="https://greenwood.edu.in/admissions", visits=1250, enquiries=45, conversions=12, conversion_rate=Decimal("26.67"), cost=_d(45000))

        # --- GPS Tracking ---
        from gps_tracking.models import BusGPSPosition, RouteDeviationAlert, BoardingEvent
        # Generate GPS positions for each bus's trips
        for trip in Trip.objects.filter(route__school=school):
            bus = trip.route.bus
            for h in range(8, 0, -1):
                BusGPSPosition.objects.create(
                    bus=bus, trip=trip, latitude=Decimal(f"12.97{random.randint(1000,9999)}"), longitude=Decimal(f"77.59{random.randint(1000,9999)}"),
                    speed_kmph=Decimal(random.randint(0, 40)), heading=Decimal(random.randint(0, 359)),
                    distance_from_start_km=Decimal(f"{(8-h)*2.5:.2f}"), distance_to_next_stop_km=Decimal(f"{random.randint(0, 5):.2f}"),
                    is_delayed=bool(random.randint(0,1)), delay_minutes=random.randint(0, 15),
                    recorded_at=timezone.now() - timedelta(hours=h),
                )
        # Boarding events
        for trip in Trip.objects.filter(route__school=school):
            for s in random.sample(students, 5):
                BoardingEvent.objects.create(bus=trip.route.bus, trip=trip, student=s, event_type="board", verification_method="rfid", is_verified=True, timestamp=timezone.now() - timedelta(hours=random.randint(1, 5)))
        RouteDeviationAlert.objects.create(bus=Bus.objects.filter(school=school).first(), actual_lat=Decimal("12.9700000"), actual_lng=Decimal("77.5900000"), deviation_meters=200, severity="medium", is_resolved=False)

        # --- Biometric ---
        from biometric.models import BiometricDevice, BiometricLog, BiometricEnrollment, RFIDCard
        d1 = BiometricDevice.objects.create(school=school, name="Main Gate Fingerprint", device_type="fingerprint", location="Main Gate", vendor="eSSL", serial_number="ESSL-GATE-001", is_active=True, last_sync_at=timezone.now() - timedelta(minutes=5))
        d2 = BiometricDevice.objects.create(school=school, name="Admin Office RFID", device_type="rfid", location="Admin Office", vendor="ZKTeco", serial_number="ZK-RFID-002", is_active=True)
        # Enroll some students/staff
        for emp in Employee.objects.filter(school=school, status="active")[:5]:
            BiometricEnrollment.objects.create(device=d1, biometric_id=f"EMP-{emp.employee_id}", employee=emp, enrolled_at=today - timedelta(days=30))
        for s in students[:5]:
            BiometricEnrollment.objects.create(device=d2, biometric_id=f"STU-{s.admission_number}", student=s, enrolled_at=today - timedelta(days=30))
        # 30 punch logs
        for _ in range(30):
            en = random.choice(BiometricEnrollment.objects.all())
            BiometricLog.objects.create(device=en.device, biometric_id=en.biometric_id, punch_time=timezone.now() - timedelta(hours=random.randint(0, 48)), punch_type=random.choice(["in","out"]), matched_user=en.user, matched_student=en.student, matched_employee=en.employee, is_matched=True)
        # 5 unmatched
        for _ in range(5):
            BiometricLog.objects.create(device=d1, biometric_id=f"UNK-{random.randint(1,99)}", punch_time=timezone.now() - timedelta(hours=random.randint(1, 24)), is_matched=False)
        # RFID cards
        for s in students[:5]:
            RFIDCard.objects.create(school=school, card_number=f"RFID-{s.admission_number}", issued_to_student=s, issued_on=today - timedelta(days=30))

        # --- Edge AI ---
        from edge_ai.models import EdgeDevice, AIModel, EdgeModelDeployment, CameraModelConfig, OfflineEventBuffer
        edge1 = EdgeDevice.objects.create(school=school, name="Edge Appliance 1", hostname="edge-01.local", ip_address="192.168.1.101", mac_address="AA:BB:CC:DD:EE:01", location="Main Block", cpu="Intel NUC i5", memory_gb=8, gpu="Intel Iris Xe", is_online=True, last_heartbeat=timezone.now() - timedelta(minutes=2), firmware_version="2.1.4")
        edge2 = EdgeDevice.objects.create(school=school, name="Edge Appliance 2", hostname="edge-02.local", ip_address="192.168.1.102", location="Lab Block", cpu="Raspberry Pi 4", memory_gb=4, is_online=False, firmware_version="2.0.8")
        m1 = AIModel.objects.create(name="YOLOv8 Person Counting", task="person_count", version="1.2", framework="onnx", description="Anonymous person counting for occupancy estimation.", is_active=True)
        m2 = AIModel.objects.create(name="Fall Detection CNN", task="fall_detection", version="1.0", framework="pytorch", description="Detect fall-like events for student safety.", is_active=True)
        EdgeModelDeployment.objects.create(edge_device=edge1, model=m1, is_active=True, config={"threshold": 0.7})
        EdgeModelDeployment.objects.create(edge_device=edge1, model=m2, is_active=True, config={"threshold": 0.6})
        # Per-camera configs
        for cam in Camera.objects.filter(school=school):
            CameraModelConfig.objects.create(camera=cam, model=m1, confidence_threshold=Decimal("0.65"), is_enabled=True, false_positive_count=random.randint(0, 10))
        # Buffer entries
        for _ in range(5):
            OfflineEventBuffer.objects.create(edge_device=edge1, camera=Camera.objects.filter(school=school).first(), event_payload={"event": "person_count", "count": random.randint(5, 30)}, buffered_at=timezone.now() - timedelta(hours=random.randint(1, 24)), is_synced=False)

        # --- Predictive Analytics ---
        from predictive_analytics.models import Forecast, WhatIfScenario, Anomaly, Benchmark, ManagementSummary
        for metric_label in ["enrollment","fee_collection","admissions"]:
            Forecast.objects.create(school=school, metric=metric_label, period_label=f"2026-{today.month+1:02d}", forecast_value=_d(random.randint(100000, 2000000)), lower_bound=_d(80000), upper_bound=_d(1200000), confidence_pct=Decimal("68.00"), methodology="moving_average_3month", assumptions="Assumes stable trends.", is_estimate=True)
        WhatIfScenario.objects.create(school=school, name="Enrollment +15%", description="If enrollment grows by 15% next year.", parameter_changes={"enrollment_change_pct": "15"}, projected_revenue=_d(7500000), projected_expenses=_d(5500000), projected_surplus=_d(2000000), created_by=principal_user)
        Anomaly.objects.create(school=school, domain="attendance", severity="high", description="Class 8B attendance dropped 20% below normal.", detected_at=timezone.now() - timedelta(days=2), metric_value=Decimal("62"), expected_value=Decimal("85"), deviation_pct=Decimal("27"), is_resolved=False)
        Benchmark.objects.create(school=school, branch_label="Group", metric="enrollment", value=_d(500), period_label=f"FY{today.year}", notes="Total across all branches")
        ManagementSummary.objects.create(school=school, period_label=f"{today.strftime('%B %Y')}", summary_text="Overall operations stable. 50 students enrolled, 5 open incidents (1 high), fee collection at 60% of target. Top issue: 3 students below 75% attendance in Grade 8B.", key_highlights=["Enrollment growth +12%","Fee collection ₹18.5L this month"], concerns=["3 students at attendance risk","1 critical incident open"], recommendations=["Schedule parent meeting for attendance risk students","Review lab safety protocols"])

        # --- API Platform ---
        from api_platform.models import OAuthClient, APIKey, APIUsageLog, Webhook, DeveloperAccount, IntegrationModule
        OAuthClient.objects.create(school=school, name="Tally Sync Integration", description="TallyPrime bidirectional sync", redirect_uris=["https://tally.example.com/callback"], grant_types=["client_credentials"], scopes=["read:fees","write:vouchers"], is_active=True)
        APIKey.objects.create(school=school, name="Mobile App Key", scopes=["read:students","read:attendance","read:fees"], is_active=True, created_by=principal_user)
        for evt in ["fee.received","student.absent","incident.open","bus.delayed"]:
            Webhook.objects.create(school=school, target_url=f"https://example.com/webhook/{evt.split('.')[0]}", event=evt, is_active=True)
        for _ in range(15):
            APIUsageLog.objects.create(api_key=APIKey.objects.filter(school=school).first(), endpoint=random.choice(["/api-mobile/parent/children/","/api-mobile/student/1/attendance/","/api-mobile/teacher/today/"]), method="GET", status_code=random.choice([200,200,404,500]), response_time_ms=random.randint(20, 500))
        DeveloperAccount.objects.create(user=principal_user, company="Greenwood IT", is_sandbox=False, is_verified=True)
        for name, cat in [("TallyPrime","accounting"),("Zoho Books","accounting"),("QuickBooks","accounting"),("Feecounter","payment"),("Securify","biometric"),("Verloop","communication"),("UDISE+","gov")]:
            IntegrationModule.objects.create(name=name, category=cat, description=f"Official {name} integration module.", is_official=True)

        # --- Async Tasks ---
        from async_tasks.models import RegisteredTask, TaskRun, ScheduledJob
        for name, desc, cat, sched in [("send_absent_notifications","Send SMS to parents of absent students","notification","cron 0 9 * * *"),("sync_tally","Push vouchers to TallyPrime","sync","cron 0 18 * * *"),("monthly_management_report","Generate monthly management summary","report","cron 0 8 1 * *"),("ai_attendance_risk","Run AI attendance risk analysis","ai","cron 0 6 * * *"),("cleanup_audit_logs","Delete audit logs older than 1 year","cleanup","cron 0 2 * * 0")]:
            RegisteredTask.objects.create(name=name, description=desc, category=cat, default_schedule=sched, is_enabled=True)
        for t in RegisteredTask.objects.all()[:3]:
            TaskRun.objects.create(school=school, task=t, triggered_by=acc_user, status=random.choice(["succeeded","succeeded","failed"]), started_at=timezone.now() - timedelta(hours=random.randint(1, 48)), completed_at=timezone.now() - timedelta(minutes=random.randint(5, 60)), duration_sec=Decimal(random.randint(1, 30)), result_summary="Completed successfully." if random.random()>0.3 else "Failed with timeout.")
        ScheduledJob.objects.create(school=school, task=RegisteredTask.objects.first(), name="Daily Absent Notification", schedule_type="cron", cron_expr="0 9 * * *", next_run_at=timezone.now() + timedelta(hours=8), is_active=True, last_run_at=timezone.now() - timedelta(hours=16))

        # --- RAG AI ---
        from rag_ai.models import KnowledgeBase, RAGQuery, AIModelConfig
        for title, stype, content in [
            ("Admission Policy 2026","policy","Admissions are open from Jan to March. Minimum age for Grade 1 is 5 years 10 months as on June 1."),
            ("Fee Refund Policy","policy","Fees are non-refundable except in case of mid-term withdrawal with prior notice of 30 days. Caution deposit is refundable."),
            ("Transport Rules","policy","Bus routes are finalized in April. Pickup times may vary by 5-10 minutes. Parents must be present at pickup point."),
            ("Library FAQ","faq","Students can borrow up to 3 books for 14 days. Late fee is ₹5 per day per book. Reference books are not issued."),
            ("Exam Promotion Criteria","academic","Minimum 33% in each subject required for promotion to next class. Internal assessment carries 20% weightage."),
            ("CBSE Affiliation Details","compliance","School is CBSE-affiliated since 1998. Affiliation number: 830654. Renewal due in 2028."),
        ]:
            KnowledgeBase.objects.create(school=school, source_type=stype, title=title, content=content, is_active=True)
        AIModelConfig.objects.create(school=school, provider="mocked", model_name="mocked-engine-v1", is_active=True)
        # Sample RAG query
        RAGQuery.objects.create(user=principal_user, school=school, question="What is the admission age criteria?", db_answer="No DB data for this question.", kb_citations=[{"title":"Admission Policy 2026","content":"Minimum age for Grade 1 is 5 years 10 months as on June 1."}], final_answer="Per admission policy: Minimum age for Grade 1 is 5 years 10 months as on June 1.", is_estimate=False, sources=["KnowledgeBase: Admission Policy 2026"])

        # --- Extras (Section 43 advanced modules) ---
        from extras.models import (
            Sport, SportsTeam, SportsEvent, House, HouseAllocation, HouseCompetition,
            Scholarship, ScholarshipApplication, AlumniProfile, CareerResource,
            ClinicVisit, Visitor, ParkingSpot, EnergyReading, SolarGeneration,
            WasteRecord, StoreItem, StoreSale, UniformItem, UniformOrder, Certificate,
            Donation, DonationCampaign, RankingRecord,
        )
        sports_data = [("Cricket","Monsoon"),("Football","Winter"),("Basketball","Winter"),("Athletics","Summer"),("Badminton","Winter")]
        for name, season in sports_data:
            sp = Sport.objects.create(school=school, name=name, coach=random.choice(teachers).user, season=season, is_active=True)
            SportsTeam.objects.create(sport=sp, name=f"{name} Team A", captain=random.choice(students))
        for _ in range(3):
            SportsEvent.objects.create(school=school, name=random.choice(["Inter-house Cricket","District Football","Annual Athletics Meet"]), sport=Sport.objects.first(), date=today + timedelta(days=random.randint(7, 60)), venue="School Ground", result="pending")
        for name, color in [("Red House","red"),("Blue House","blue"),("Green House","green"),("Yellow House","yellow")]:
            h = House.objects.create(school=school, name=name, color=color, motto=f"{name} leads the way", house_master=random.choice(teachers).user, points=random.randint(100, 500))
            for s in random.sample(students, 3):
                HouseAllocation.objects.create(house=h, student=s)
            HouseCompetition.objects.create(house=h, name="Annual Day Competition", date=today - timedelta(days=10), points_awarded=random.randint(20, 50))
        # Scholarship
        Scholarship.objects.create(school=school, name="Merit Scholarship", eligibility_criteria="Top 10% in annual exam", amount=_d(10000), application_deadline=today + timedelta(days=30), is_active=True)
        Scholarship.objects.create(school=school, name="Need-based Scholarship", eligibility_criteria="Annual family income < 5L", amount=_d(15000), is_active=True)
        for sc in Scholarship.objects.filter(school=school):
            for s in random.sample(students, 2):
                ScholarshipApplication.objects.create(scholarship=sc, student=s, applied_on=today - timedelta(days=random.randint(1, 20)), status=random.choice(["pending","approved"]))
        # Alumni
        for i in range(8):
            AlumniProfile.objects.create(school=school, name=f"Alumni{i+1} {random.choice(LAST_NAMES)}", graduation_year=random.randint(2010, 2022), email=f"alumni{i+1}@example.com", phone=f"+91 9986{i}{random.randint(100000, 999999)}", current_occupation=random.choice(["Engineer","Doctor","Architect","Teacher","Entrepreneur","Banker"]), city=random.choice(["Bengaluru","Mumbai","Delhi","Chennai","Hyderabad"]), is_active_member=True)
        # Career resources
        for title, rtype in [("Engineering careers after 12th","article"),("NEET preparation guide","article"),("Career counselling webinar","webinar"),("Top 10 careers in 2026","article")]:
            CareerResource.objects.create(school=school, title=title, description=f"Resource on {title}", resource_type=rtype, url="https://example.com/resource", tags="career,post-12th")
        # Clinic visits (restricted)
        for _ in range(5):
            ClinicVisit.objects.create(school=school, student=random.choice(students), visit_date=timezone.now() - timedelta(days=random.randint(0, 30)), symptoms=random.choice(["Fever","Headache","Stomach pain","Injury during play"]), treatment_given=random.choice(["Rest","Paracetamol","First aid","Sent home"]), medications_administered="OTC medication", referred_to_hospital=bool(random.randint(0,1)), parent_notified=True, attended_by=random.choice(teachers).user)
        # Visitors
        for _ in range(5):
            Visitor.objects.create(school=school, name=f"Visitor{random.randint(1,99)}", organization=random.choice(["XYZ Corp","Parents Association","CBSE Board","Vendor Co"]), purpose=random.choice(["Meeting","Inspection","Demo","Delivery"]), visiting=principal_user, phone=f"+91 9986{random.randint(100000,999999)}", in_time=timezone.now() - timedelta(hours=random.randint(1, 8)), is_approved=True, approved_by=principal_user)
        # Parking
        for i in range(10):
            ParkingSpot.objects.create(school=school, spot_number=f"P{i+1:02d}", zone="A", is_occupied=bool(random.randint(0,1)))
        # Energy & Solar & Waste
        for d in range(7):
            EnergyReading.objects.create(school=school, reading_date=today - timedelta(days=d), electricity_kwh=_d(random.randint(200, 400)), water_litres=_d(random.randint(10000, 30000)), cost=_d(random.randint(20000, 50000)))
            SolarGeneration.objects.create(school=school, date=today - timedelta(days=d), kwh_generated=_d(random.randint(50, 150)), kwh_consumed=_d(random.randint(40, 120)), kwh_exported=_d(random.randint(0, 30)), savings_amount=_d(random.randint(500, 1500)))
            WasteRecord.objects.create(school=school, date=today - timedelta(days=d), waste_type=random.choice(["biodegradable","recyclable","general"]), weight_kg=_d(random.randint(5, 30)), disposal_method="Composting / Recycling", vendor=random.choice(["EcoVendor A","EcoVendor B"]))
        # Store
        for name, cat, price, stock in [("Notebook","book", 45, 200),("Pen","stationery", 10, 500),("Pencil","stationery", 5, 300),("School Bag","supplies", 500, 30),("Tiffin Box","supplies", 150, 50)]:
            StoreItem.objects.create(school=school, name=name, category=cat, sku=f"SKU-{name[:3].upper()}", price=_d(price), stock_qty=stock)
        StoreSale.objects.create(school=school, item=StoreItem.objects.first(), quantity=2, sale_date=today, buyer=acc_user, amount=_d(90))
        # Uniforms
        for name in [("T-Shirt", "S,M,L,XL"), ("Trousers", "30,32,34,36"), ("Skirt", "S,M,L"), ("Sports Jersey", "S,M,L,XL")]:
            UniformItem.objects.create(school=school, name=name[0], sizes=name[1], price=_d(random.randint(300, 800)), stock_by_size={"S":5,"M":8,"L":6,"XL":3})
        UniformOrder.objects.create(student=students[0], item=UniformItem.objects.first(), size="M", quantity=1, status="delivered", amount=_d(500))
        # Certificates
        for s in students[:5]:
            Certificate.objects.create(school=school, student=s, certificate_type="bonafide", certificate_number=f"Bon-{s.admission_number}", issued_on=today, issued_by=principal_user, purpose="Bank account opening")
        # Donations
        DonationCampaign.objects.create(school=school, title="Building Fund 2026", description="Help build new science block", target_amount=_d(5000000), collected_amount=_d(1250000), starts_on=today - timedelta(days=60), ends_on=today + timedelta(days=300), is_active=True)
        for _ in range(5):
            Donation.objects.create(school=school, donor_name=f"Donor{random.randint(1,99)} {random.choice(LAST_NAMES)}", donor_email=f"donor{random.randint(1,99)}@example.com", amount=_d(random.randint(1000, 100000)), donation_date=today - timedelta(days=random.randint(1, 60)), payment_mode="upi", receipt_number=f"DN-{random.randint(10000,99999)}", purpose="Building Fund", is_tax_deductible=True)
        RankingRecord.objects.create(school=school, year=today.year, ranking_type="Magazine", rank=12, score=Decimal("86.50"), criteria={"academics": 90, "sports": 80, "infrastructure": 88, "parents": 88}, source="Education World Rankings")

        self.stdout.write(self.style.SUCCESS(f"Seed complete. Login as admin@aischool.in / admin123 (SaaS Super Admin), or principal@greenwood.edu.in / principal123 (Principal)."))
        self.stdout.write(self.style.SUCCESS("Other logins: vp123, accounts123, admissions123, teacher123, hr123, transport123, security123, parent123, student123 — all @greenwood.edu.in"))


def _grade(pct, max_marks):
    pct = (pct / max_marks) * 100 if max_marks else 0
    if pct >= 90: return "A+"
    if pct >= 80: return "A"
    if pct >= 70: return "B"
    if pct >= 60: return "C"
    if pct >= 50: return "D"
    if pct >= 33: return "E"
    return "F"
