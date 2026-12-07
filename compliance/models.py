"""Compliance, Governance & Audit (section 37) — India-specific."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class ComplianceRecord(models.Model):
    """School recognition / affiliation / safety compliance records."""
    class Category(models.TextChoices):
        RECOGNITION = "recognition", "School Recognition"
        AFFILIATION = "affiliation", "CBSE/ICSE/State Affiliation"
        UDISE = "udise", "UDISE+ Records"
        FIRE = "fire", "Fire Safety Certificate"
        BUILDING = "building", "Building Safety Certificate"
        SANITATION = "sanitation", "Sanitation Certificate"
        WATER = "water", "Water Quality Certificate"
        TRANSPORT = "transport", "Transport Compliance"
        STAFF_QUALIFICATION = "staff_qual", "Staff Qualification Records"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="compliance_records")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    name = models.CharField(max_length=300)
    issuing_authority = models.CharField(max_length=200, blank=True)
    certificate_number = models.CharField(max_length=100, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    file = models.FileField(upload_to="compliance/", null=True, blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["valid_until"]


class ComplianceCalendarItem(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="compliance_calendar")
    title = models.CharField(max_length=300)
    due_date = models.DateField()
    description = models.TextField(blank=True)
    responsible_department = models.CharField(max_length=100, blank=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(
        max_length=15,
        choices=[("pending","Pending"),("in_progress","In Progress"),("completed","Completed"),("overdue","Overdue")],
        default="pending",
    )
    completed_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["due_date"]


class Committee(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="committees")
    name = models.CharField(max_length=200)
    purpose = models.TextField(blank=True)
    chairperson = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="committee_chairs")
    members = models.ManyToManyField(User, related_name="committee_memberships", blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class Meeting(models.Model):
    committee = models.ForeignKey(Committee, on_delete=models.CASCADE, related_name="meetings")
    title = models.CharField(max_length=300)
    date = models.DateField()
    attendees = models.ManyToManyField(User, blank=True)
    agenda = models.TextField(blank=True)
    minutes = models.TextField(blank=True)
    resolutions = models.TextField(blank=True)
    chaired_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="chaired_meetings")
    created_at = models.DateTimeField(default=timezone.now)


class Inspection(models.Model):
    class Type(models.TextChoices):
        INTERNAL = "internal", "Internal Audit"
        EXTERNAL = "external", "External Audit"
        BOARD = "board", "Board Inspection"
        GOVERNMENT = "govt", "Government Inspection"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="inspections")
    inspection_type = models.CharField(max_length=15, choices=Type.choices, default=Type.INTERNAL)
    agency = models.CharField(max_length=200, blank=True)
    conducted_on = models.DateField(default=timezone.localdate)
    findings = models.TextField(blank=True)
    corrective_actions = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    resolved_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class AuditTrail(models.Model):
    """Internal audit log for compliance — tracks who did what to sensitive records."""
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_trail_records")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="compliance_audit_actions")
    action = models.CharField(max_length=200)
    entity_type = models.CharField(max_length=100, blank=True)
    entity_id = models.CharField(max_length=50, blank=True)
    before_state = models.JSONField(default=dict, blank=True)
    after_state = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-timestamp"]
