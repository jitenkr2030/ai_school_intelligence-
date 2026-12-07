from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from students.models import Student


class Attendance(models.Model):
    """Daily / period-wise attendance record for a student."""

    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        LATE = "late", "Late"
        LEAVE = "leave", "On Leave"
        HALF_DAY = "half_day", "Half Day"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PRESENT)
    period = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Period number if period-wise")
    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_marked")
    marked_at = models.DateTimeField(default=timezone.now)
    source = models.CharField(max_length=30, default="manual", help_text="manual/biometric/rfid/qr")
    notes = models.CharField(max_length=300, blank=True)

    class Meta:
        unique_together = [("student", "date", "period")]
        ordering = ["-date", "student"]
        indexes = [models.Index(fields=["date", "status"])]


class LeaveApplication(models.Model):
    class ApplicantType(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "Staff"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="leave_applications")
    applicant_type = models.CharField(max_length=10, choices=ApplicantType.choices, default="student")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, null=True, blank=True, related_name="leaves")
    staff = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="leaves")
    from_date = models.DateField()
    to_date = models.DateField()
    reason = models.CharField(max_length=300)
    status = models.CharField(
        max_length=15,
        choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")],
        default="pending",
    )
    applied_on = models.DateTimeField(default=timezone.now)
    decided_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="leave_decisions")
    decided_on = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-applied_on"]


class AttendanceCorrection(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance_corrections")
    date = models.DateField()
    requested_status = models.CharField(max_length=15, choices=Attendance.Status.choices)
    reason = models.CharField(max_length=300)
    status = models.CharField(
        max_length=15,
        choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")],
        default="pending",
    )
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_correction_requests")
    decided_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_correction_decisions")
    requested_at = models.DateTimeField(default=timezone.now)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-requested_at"]


class AttendanceSummary(models.Model):
    """Per-student monthly summary — used for AI absenteeism analysis."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance_summaries")
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    working_days = models.PositiveIntegerField(default=0)
    present_days = models.PositiveIntegerField(default=0)
    absent_days = models.PositiveIntegerField(default=0)
    late_days = models.PositiveIntegerField(default=0)
    leave_days = models.PositiveIntegerField(default=0)
    attendance_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    risk_flag = models.BooleanField(default=False, help_text="AI flag: <75% or recurring absences")

    class Meta:
        unique_together = [("student", "year", "month")]
        ordering = ["-year", "-month"]
