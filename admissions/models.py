from django.db import models
from django.utils import timezone
from tenants.models import School, AcademicYear
from students.models import Class, Student
from users.models import User


class Enquiry(models.Model):
    class Source(models.TextChoices):
        WEBSITE = "website", "Website"
        WALK_IN = "walk_in", "Walk-in"
        PHONE = "phone", "Phone Call"
        WHATSAPP = "whatsapp", "WhatsApp"
        REFERRAL = "referral", "Referral"
        NEWSPAPER = "newspaper", "Newspaper Ad"
        SOCIAL_MEDIA = "social", "Social Media"
        HOARDING = "hoarding", "Hoardings"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        FOLLOW_UP = "follow_up", "Follow-up"
        APPLICATION = "application", "Application Submitted"
        TEST = "test", "Test / Interview"
        OFFERED = "offered", "Offered"
        ADMITTED = "admitted", "Admitted"
        LOST = "lost", "Lost"
        WITHDRAWN = "withdrawn", "Withdrawn"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="enquiries")
    student_first_name = models.CharField(max_length=100)
    student_last_name = models.CharField(max_length=100, blank=True)
    parent_name = models.CharField(max_length=200)
    parent_phone = models.CharField(max_length=30)
    parent_email = models.EmailField(blank=True)
    class_applying = models.ForeignKey(Class, on_delete=models.SET_NULL, null=True, blank=True, related_name="enquiries")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.WEBSITE)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_enquiries")
    notes = models.TextField(blank=True)
    followup_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    lost_reason = models.CharField(max_length=300, blank=True)
    converted_student = models.OneToOneField(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="converted_enquiry")

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["school", "status"])]


class Followup(models.Model):
    class Mode(models.TextChoices):
        CALL = "call", "Phone Call"
        WHATSAPP = "whatsapp", "WhatsApp"
        EMAIL = "email", "Email"
        VISIT = "visit", "In-person Visit"
        SMS = "sms", "SMS"

    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name="followups")
    mode = models.CharField(max_length=15, choices=Mode.choices, default=Mode.CALL)
    date = models.DateTimeField(default=timezone.now)
    notes = models.TextField()
    outcome = models.CharField(max_length=300, blank=True, help_text="Next step or result of follow-up")
    done_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="followups_done")

    class Meta:
        ordering = ["-date"]


class AdmissionTest(models.Model):
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name="tests", null=True, blank=True)
    test_date = models.DateField()
    subject = models.CharField(max_length=100, blank=True)
    max_marks = models.PositiveIntegerField(default=100)
    marks_obtained = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    result = models.CharField(
        max_length=15,
        choices=[("pending", "Pending"), ("pass", "Pass"), ("fail", "Fail")],
        default="pending",
    )
    interview_date = models.DateField(null=True, blank=True)
    interview_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-test_date"]
