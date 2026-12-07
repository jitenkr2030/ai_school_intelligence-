from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class Camera(models.Model):
    """CCTV camera registration — video stream itself is mocked."""

    class Status(models.TextChoices):
        ONLINE = "online", "Online"
        OFFLINE = "offline", "Offline"
        MAINTENANCE = "maintenance", "Maintenance"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="cameras")
    name = models.CharField(max_length=200)
    location = models.CharField(max_length=200, help_text="Building / Floor / Room")
    stream_url = models.CharField(max_length=500, blank=True, help_text="RTSP / ONVIF URL")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ONLINE)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    is_recording = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]


class CameraAlert(models.Model):
    class AlertType(models.TextChoices):
        UNAUTHORIZED_ENTRY = "unauthorized_entry", "Unauthorized Entry"
        CROWDING = "crowding", "Unusual Crowding"
        EXIT_OBSTRUCTION = "exit_obstruction", "Exit Obstruction"
        AFTER_HOURS = "after_hours", "After-Hours Activity"
        FIRE_SMOKE = "fire_smoke", "Fire / Smoke"
        FALL = "fall", "Fall-like Event"
        OFFLINE = "offline", "Camera Offline"

    camera = models.ForeignKey(Camera, on_delete=models.CASCADE, related_name="alerts")
    alert_type = models.CharField(max_length=30, choices=AlertType.choices)
    timestamp = models.DateTimeField(default=timezone.now)
    confidence = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Edge model confidence (0-1)")
    reviewed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    review_notes = models.TextField(blank=True)
    incident = models.OneToOneField("Incident", on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]


class Incident(models.Model):
    class Category(models.TextChoices):
        UNAUTHORIZED_ENTRY = "unauthorized_entry", "Unauthorized Entry"
        STUDENT_INJURY = "student_injury", "Student Injury"
        MEDICAL = "medical", "Medical Emergency"
        FIRE = "fire", "Fire Emergency"
        TRANSPORT = "transport", "Transport Incident"
        INFRASTRUCTURE = "infrastructure", "Infrastructure Hazard"
        MISSING_PROPERTY = "missing_property", "Missing Property"
        PLAYGROUND = "playground", "Playground Incident"
        LABORATORY = "laboratory", "Laboratory Safety"
        SECURITY = "security", "Security Incident"
        OTHER = "other", "Other"

    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"
        CRITICAL = "critical", "Critical"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        INVESTIGATING = "investigating", "Investigating"
        ACTION_PENDING = "action_pending", "Corrective Action Pending"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="incidents")
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.OTHER)
    severity = models.CharField(max_length=15, choices=Severity.choices, default=Severity.LOW)
    location = models.CharField(max_length=200, blank=True)
    incident_date = models.DateField(default=timezone.localdate)
    incident_time = models.TimeField(null=True, blank=True)
    description = models.TextField()
    evidence = models.TextField(blank=True, help_text="CCTV reference / file names")
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_incidents")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    corrective_action = models.TextField(blank=True)
    resolution = models.TextField(blank=True)
    parent_notified = models.BooleanField(default=False)
    closed_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-incident_date", "-created_at"]


class EmergencyContact(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="emergency_contacts")
    name = models.CharField(max_length=200)
    role = models.CharField(max_length=100)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    priority = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["priority"]


class SafetyCheck(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="safety_checks")
    check_type = models.CharField(max_length=100, help_text="Fire drill / Exit inspection / etc.")
    date = models.DateField(default=timezone.localdate)
    result = models.CharField(max_length=50, choices=[("pass", "Pass"), ("fail", "Fail"), ("partial", "Partial")], default="pass")
    notes = models.TextField(blank=True)
    checked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-date"]
