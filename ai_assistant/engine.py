"""AI Principal Assistant — natural-language Q&A over real DB data.

Pattern-matched intent engine. No external LLM call. Returns data-grounded
answers with source references, calculation methods and reporting period.
Supports common English and a few Hindi keywords.
"""
import re
from decimal import Decimal
from datetime import date, timedelta
from django.db.models import Sum, Count, Q, Avg
from django.utils import timezone

from tenants.models import School
from students.models import Student, Class
from attendance.models import Attendance, AttendanceSummary
from academics.models import Mark, Exam, Subject
from fees.models import FeeInvoice, FeePayment, Expense
from staff.models import Employee
from admissions.models import Enquiry
from safety.models import Incident, Camera
from transport.models import Bus, Route, Trip


HINTS = [
    ("How many students are absent today?", "absent"),
    ("Which classes have the highest absenteeism?", "high_absent_class"),
    ("How many students have attendance below 75 percent?", "low_attendance"),
    ("How many students joined this month?", "joined_month"),
    ("Which subjects are showing declining performance?", "subject_decline"),
    ("How much fee was collected this month?", "fee_collected"),
    ("How much fee is outstanding?", "fee_outstanding"),
    ("How many teachers are available today?", "teachers_available"),
    ("How many enquiries were received this week?", "enquiries_week"),
    ("What is our admission conversion rate?", "conversion"),
    ("How many classrooms are being utilized?", "classroom_util"),
    ("Are there any unresolved safety incidents?", "open_incidents"),
    ("What are the five most important issues today?", "top_issues"),
    ("How many cameras are offline?", "cameras_offline"),
]


def _today():
    return timezone.localdate()


def detect_intent(q):
    """Map a free-text question to an intent key."""
    ql = q.lower()
    # Hindi / English keyword matches
    if any(k in ql for k in ["absent", "anupastit", "गैरहाज़र", "absenteeism", "अनुपस्थित"]):
        if any(k in ql for k in ["which class", "highest", "class with", "kaunsi class", "class me"]):
            return "high_absent_class"
        return "absent_today"
    if any(k in ql for k in ["below 75", "<75", "low attendance", "kam attendance", "attendance risk", "75 percent", "75%"]):
        return "low_attendance"
    if any(k in ql for k in ["joined", "admission this month", "naya admission", "new admission"]):
        return "joined_month"
    if any(k in ql for k in ["declining", "decline", "performance drop", "girti"]):
        return "subject_decline"
    if any(k in ql for k in ["collected this month", "fee collected", "fees collected", "vasuli", "collection month"]):
        return "fee_collected"
    if any(k in ql for k in ["outstanding", "baki", "due fee", "fee due", "baaki"]):
        return "fee_outstanding"
    if any(k in ql for k in ["teacher available", "how many teacher", "teacher today", "kitne teacher"]):
        return "teachers_available"
    if any(k in ql for k in ["enquir", "lead this week", "queries this week", "enquiry"]):
        return "enquiries_week"
    if any(k in ql for k in ["conversion", "convert", "conversion rate", "conversion ratio"]):
        return "conversion"
    if any(k in ql for k in ["classroom", "room utiliz", "rooms vacant", "classroom utilis"]):
        return "classroom_util"
    if any(k in ql for k in ["unresolved", "open incident", "pending incident", "incident"]):
        return "open_incidents"
    if any(k in ql for k in ["camera offline", "cameras offline", "off cam", "offline camera"]):
        return "cameras_offline"
    if any(k in ql for k in ["top issue", "important issue", "priority", "five most", "5 most"]):
        return "top_issues"
    if any(k in ql for k in ["highest outstanding", "class with outstanding"]):
        return "class_outstanding"
    return "unknown"


def answer(query, school, user):
    """Return a structured response dict: text, sources, period, is_estimate, calculation."""
    intent = detect_intent(query)
    today = _today()
    period = f"as of {today.isoformat()}"
    sources = []
    calc = ""
    is_estimate = False

    if intent == "absent_today":
        absent = Attendance.objects.filter(student__school=school, date=today, status="absent").count()
        total = Student.objects.filter(school=school, status="active").count()
        present = Attendance.objects.filter(student__school=school, date=today, status="present").count()
        text = f"{absent} student(s) were marked absent today. {present} are present out of {total} active students."
        calc = f"Absent = total absent attendance records for {today}. Total active students from student master."
        sources = [f"Attendance table (date={today}, status=absent)", "Student master (status=active)"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "high_absent_class":
        # Per class: present/total today
        rows = []
        for c in Class.objects.filter(school=school):
            total = c.students.filter(status="active").count()
            if not total:
                continue
            present = Attendance.objects.filter(student__class_obj=c, date=today, status="present").count()
            absent = total - present
            pct = (present / total * 100) if total else 0
            rows.append((c.name, present, total, absent, pct))
        rows.sort(key=lambda r: -r[3])
        if not rows:
            text = "No attendance data available for today."
        else:
            top = rows[:5]
            text = "Top classes by number of absentees today:\n" + "\n".join(
                f"  • {r[0]}: {r[3]} absent of {r[2]} ({r[4]:.0f}% present)" for r in top
            )
        calc = "Per class: total active students − present today. Sorted descending by absent count."
        sources = ["Attendance table grouped by student.class_obj_id"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "low_attendance":
        summaries = AttendanceSummary.objects.filter(student__school=school, year=today.year, month=today.month, attendance_pct__lt=75)
        count = summaries.count()
        names = list(summaries.values_list("student__first_name", "student__last_name", "attendance_pct")[:10])
        text = f"{count} student(s) have attendance below 75% this month."
        if names:
            text += " Examples:\n" + "\n".join(f"  • {n[0]} {n[1] or ''} — {n[2]:.1f}%" for n in names)
        calc = "Aggregated from AttendanceSummary table for current month. Threshold = 75%."
        sources = ["AttendanceSummary (year/month=current, attendance_pct<75)"]
        return {"intent": intent, "text": text, "sources": sources, "period": f"month of {today.strftime('%B %Y')}", "is_estimate": False, "calculation": calc}

    if intent == "joined_month":
        count = Student.objects.filter(school=school, admission_date__month=today.month, admission_date__year=today.year).count()
        text = f"{count} student(s) joined this month (admission date in {today.strftime('%B %Y')})."
        calc = "Count of students where admission_date is in current month/year."
        sources = ["Student master (admission_date)"]
        return {"intent": intent, "text": text, "sources": sources, "period": today.strftime("%B %Y"), "is_estimate": False, "calculation": calc}

    if intent == "subject_decline":
        # Compare latest two exam averages per subject
        exams = Exam.objects.filter(school=school).order_by("-start_date")
        if exams.count() < 2:
            text = "Not enough exam data to detect performance trends. At least two exams are needed."
            return {"intent": intent, "text": text, "sources": [], "period": period, "is_estimate": True, "calculation": "Requires ≥2 exams for trend analysis."}
        latest, prev = exams[0], exams[1]
        declining = []
        for s in Subject.objects.filter(school=school):
            latest_avg = Mark.objects.filter(exam=latest, subject=s).aggregate(a=Avg("marks_obtained"))["a"] or 0
            prev_avg = Mark.objects.filter(exam=prev, subject=s).aggregate(a=Avg("marks_obtained"))["a"] or 0
            if latest_avg < prev_avg - 5:
                declining.append((s.name, round(prev_avg, 1), round(latest_avg, 1)))
        if not declining:
            text = f"No subjects show significant decline (>=5 marks drop) between '{prev.name}' and '{latest.name}'."
        else:
            text = f"Subjects declining between '{prev.name}' and '{latest.name}':\n" + "\n".join(f"  • {d[0]}: {d[1]} → {d[2]}" for d in declining)
        calc = "For each subject: Avg(marks) in latest exam vs Avg(marks) in previous exam. Flag drop > 5 marks."
        sources = [f"Mark table for exams '{prev.name}' and '{latest.name}'"]
        return {"intent": intent, "text": text, "sources": sources, "period": f"{prev.start_date} to {latest.start_date}", "is_estimate": True, "calculation": calc}

    if intent == "fee_collected":
        total = FeePayment.objects.filter(invoice__school=school, payment_date__month=today.month, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or Decimal(0)
        text = f"₹{total:,.0f} was collected in fees this month ({today.strftime('%B %Y')})."
        calc = "Sum of FeePayment.amount where payment_date in current month."
        sources = ["FeePayment table (current month/year)"]
        return {"intent": intent, "text": text, "sources": sources, "period": today.strftime("%B %Y"), "is_estimate": False, "calculation": calc}

    if intent == "fee_outstanding":
        outstanding = Decimal(0)
        count = 0
        for inv in FeeInvoice.objects.filter(school=school, status__in=["issued", "partial", "overdue"]):
            outstanding += inv.balance
            if inv.balance > 0:
                count += 1
        text = f"Total outstanding fees: ₹{outstanding:,.0f} across {count} invoice(s)."
        calc = "Sum of (FeeInvoice.total_amount − FeeInvoice.paid_amount) for all non-paid invoices."
        sources = ["FeeInvoice table (status in issued/partial/overdue)"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "class_outstanding":
        rows = []
        for c in Class.objects.filter(school=school):
            amt = Decimal(0)
            for inv in FeeInvoice.objects.filter(student__class_obj=c, status__in=["issued", "partial", "overdue"]):
                amt += inv.balance
            if amt:
                rows.append((c.name, amt))
        rows.sort(key=lambda r: -r[1])
        if not rows:
            text = "No outstanding fees by class."
        else:
            text = "Classes with highest outstanding fees:\n" + "\n".join(f"  • {r[0]}: ₹{r[1]:,.0f}" for r in rows[:5])
        calc = "Per class: sum of FeeInvoice.balance for non-paid invoices."
        sources = ["FeeInvoice grouped by student.class_obj_id"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "teachers_available":
        total_teachers = Employee.objects.filter(school=school, is_teacher=True, status="active").count()
        from staff.models import StaffAttendance
        on_leave = StaffAttendance.objects.filter(employee__school=school, employee__is_teacher=True, date=today, status__in=["leave", "absent"]).count()
        available = total_teachers - on_leave
        text = f"{available} of {total_teachers} teachers are available today ({on_leave} on leave/absent)."
        calc = "Active teachers − (those on leave or absent in StaffAttendance for today)."
        sources = ["Employee master (is_teacher=True, status=active)", "StaffAttendance for today"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "enquiries_week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        count = Enquiry.objects.filter(school=school, created_at__date__gte=start, created_at__date__lte=end).count()
        text = f"{count} enquiry/enquiries received this week (Mon {start} – Sun {end})."
        calc = "Count of Enquiry records where created_at falls in current ISO week."
        sources = ["Enquiry table"]
        return {"intent": intent, "text": text, "sources": sources, "period": f"{start} to {end}", "is_estimate": False, "calculation": calc}

    if intent == "conversion":
        total = Enquiry.objects.filter(school=school).count()
        admitted = Enquiry.objects.filter(school=school, status="admitted").count()
        rate = (admitted / total * 100) if total else 0
        text = f"Conversion rate: {rate:.1f}% ({admitted} admitted of {total} enquiries, all-time)."
        calc = "admitted enquiries / total enquiries × 100."
        sources = ["Enquiry table (status=admitted vs all)"]
        return {"intent": intent, "text": text, "sources": sources, "period": "all-time", "is_estimate": False, "calculation": calc}

    if intent == "classroom_util":
        total_classes = Class.objects.filter(school=school).count()
        active_sections = Student.objects.filter(school=school, status="active").values("section_id").distinct().count()
        text = f"{active_sections} of {total_classes} class(es) have at least one active section with students enrolled."
        calc = "Count of classes with sections that have ≥1 active student."
        sources = ["Student master grouped by section"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": True, "calculation": calc}

    if intent == "open_incidents":
        open_inc = Incident.objects.filter(school=school, status__in=["open", "investigating", "action_pending"])
        text = f"{open_inc.count()} unresolved safety incident(s)."
        crit = open_inc.filter(severity="critical").count()
        high = open_inc.filter(severity="high").count()
        if crit or high:
            text += f" ({crit} critical, {high} high severity)."
        calc = "Incident table where status in (open, investigating, action_pending)."
        sources = ["Incident table"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "cameras_offline":
        total = Camera.objects.filter(school=school).count()
        offline = Camera.objects.filter(school=school, status="offline").count()
        text = f"{offline} of {total} camera(s) are offline."
        calc = "Count of Camera records where status='offline'."
        sources = ["Camera table"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    if intent == "top_issues":
        issues = []
        # Pull several signals and rank
        open_inc = Incident.objects.filter(school=school, status__in=["open", "investigating", "action_pending"]).count()
        if open_inc:
            issues.append(f"{open_inc} open safety incident(s) need resolution")
        unreviewed_alerts = Camera.objects.filter(school=school).count() and __import__("safety.models", fromlist=["CameraAlert"]).CameraAlert.objects.filter(camera__school=school, reviewed=False).count()
        if unreviewed_alerts:
            issues.append(f"{unreviewed_alerts} camera alert(s) awaiting human review")
        low_att = AttendanceSummary.objects.filter(student__school=school, year=today.year, month=today.month, attendance_pct__lt=75).count()
        if low_att:
            issues.append(f"{low_att} student(s) below 75% attendance this month")
        outstanding = Decimal(0)
        oc = 0
        for inv in FeeInvoice.objects.filter(school=school, status__in=["issued", "partial", "overdue"]):
            outstanding += inv.balance
            if inv.status == "overdue":
                oc += 1
        if oc:
            issues.append(f"{oc} overdue invoice(s), ₹{outstanding:,.0f} outstanding")
        new_enq = Enquiry.objects.filter(school=school, status="new").count()
        if new_enq:
            issues.append(f"{new_enq} new enquiry/enquiries not yet contacted")
        pending_leaves = __import__("attendance.models", fromlist=["LeaveApplication"]).LeaveApplication.objects.filter(school=school, status="pending").count()
        if pending_leaves:
            issues.append(f"{pending_leaves} leave application(s) pending approval")
        text = "Top issues today:\n" + ("\n".join(f"  {i+1}. {issues[i]}" for i in range(min(5, len(issues))))) if issues else "No critical issues flagged for today."
        calc = "Composite: open incidents + unreviewed alerts + low-attendance students + overdue invoices + new enquiries + pending leaves. Top 5 by inclusion order."
        sources = ["Incident", "CameraAlert", "AttendanceSummary", "FeeInvoice", "Enquiry", "LeaveApplication"]
        return {"intent": intent, "text": text, "sources": sources, "period": period, "is_estimate": False, "calculation": calc}

    return {
        "intent": "unknown",
        "text": ("I couldn't map your question to a known intent yet. Try asking about: absent students, attendance risk, fee collected, fee outstanding, conversion rate, teachers available, enquiries this week, open incidents, cameras offline, or top issues today."),
        "sources": [],
        "period": period,
        "is_estimate": False,
        "calculation": "No intent matched. The assistant only answers questions whose intent can be detected from the keywords above.",
    }
