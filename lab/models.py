"""Laboratory Management (section 18)."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from academics.models import Class, Subject


class Laboratory(models.Model):
    class LabType(models.TextChoices):
        PHYSICS = "physics", "Physics Lab"
        CHEMISTRY = "chemistry", "Chemistry Lab"
        BIOLOGY = "biology", "Biology Lab"
        COMPUTER = "computer", "Computer Lab"
        LANGUAGE = "language", "Language Lab"
        ROBOTICS = "robotics", "Robotics Lab"
        MATH = "math", "Math Lab"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="laboratories")
    name = models.CharField(max_length=200)
    lab_type = models.CharField(max_length=20, choices=LabType.choices, default=LabType.PHYSICS)
    building = models.CharField(max_length=100, blank=True)
    floor = models.CharField(max_length=20, blank=True)
    capacity = models.PositiveIntegerField(default=30)
    in_charge = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="lab_in_charge_of")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "name")]
        ordering = ["name"]


class LabEquipment(models.Model):
    lab = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="equipment")
    name = models.CharField(max_length=200)
    asset_code = models.CharField(max_length=50, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    working_qty = models.PositiveIntegerField(default=1)
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    warranty_expiry = models.DateField(null=True, blank=True)
    is_consumable = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class Chemical(models.Model):
    """For chemistry labs."""
    lab = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="chemicals")
    name = models.CharField(max_length=200)
    cas_number = models.CharField(max_length=30, blank=True, help_text="CAS registry number")
    quantity_gm = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    hazard_level = models.CharField(
        max_length=10,
        choices=[("low","Low"),("medium","Medium"),("high","High"),("toxic","Toxic")],
        default="low",
    )
    storage_location = models.CharField(max_length=100, blank=True)
    last_restocked = models.DateField(null=True, blank=True)


class LabExperiment(models.Model):
    lab = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="experiments")
    name = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    class_obj = models.ForeignKey(Class, on_delete=models.SET_NULL, null=True, blank=True, related_name="lab_experiments")
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True)
    scheduled_date = models.DateField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    safety_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class LabAttendance(models.Model):
    """Per-student attendance for a lab session."""
    experiment = models.ForeignKey(LabExperiment, on_delete=models.CASCADE, related_name="attendance_records")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="lab_attendance")
    present = models.BooleanField(default=True)
    notes = models.CharField(max_length=300, blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    recorded_at = models.DateTimeField(default=timezone.now)


class LabIncident(models.Model):
    """Lab-specific safety incident."""
    lab = models.ForeignKey(Laboratory, on_delete=models.CASCADE, related_name="incidents")
    date = models.DateField(default=timezone.localdate)
    description = models.TextField()
    severity = models.CharField(max_length=10, choices=[("low","Low"),("medium","Medium"),("high","High")], default="low")
    corrective_action = models.TextField(blank=True)
    resolved = models.BooleanField(default=False)
    reported_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="reported_lab_incidents")
    created_at = models.DateTimeField(default=timezone.now)
