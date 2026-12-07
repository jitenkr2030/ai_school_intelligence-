"""Biometric & RFID Integration (section 29 — biometric/RFID integration).

Device registry + raw punch/event logs. Attendance import converts logs to
Attendance records via a worker (mocked here as a management command).
"""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from students.models import Student
from staff.models import Employee


class BiometricDevice(models.Model):
    class DeviceType(models.TextChoices):
        FINGERPRINT = "fingerprint", "Fingerprint Scanner"
        RFID = "rfid", "RFID Card Reader"
        FACE = "face", "Face Recognition (restricted use)"
        QR = "qr", "QR Scanner"
        PALM = "palm", "Palm Vein Scanner"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="biometric_devices")
    name = models.CharField(max_length=200)
    device_type = models.CharField(max_length=15, choices=DeviceType.choices, default=DeviceType.FINGERPRINT)
    location = models.CharField(max_length=200, blank=True)
    vendor = models.CharField(max_length=200, blank=True)
    serial_number = models.CharField(max_length=100, blank=True)
    api_endpoint = models.CharField(max_length=300, blank=True, help_text="URL of the device API or push endpoint")
    is_active = models.BooleanField(default=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class BiometricEnrollment(models.Model):
    """Maps a person's biometric ID to a system user/student/employee."""
    device = models.ForeignKey(BiometricDevice, on_delete=models.CASCADE, related_name="enrollments")
    biometric_id = models.CharField(max_length=50, help_text="Device-side biometric template ID")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="biometric_enrollments")
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="biometric_enrollments")
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name="biometric_enrollments")
    enrolled_at = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [("device", "biometric_id")]


class BiometricLog(models.Model):
    """Raw punch / scan log from a device."""
    device = models.ForeignKey(BiometricDevice, on_delete=models.CASCADE, related_name="logs")
    biometric_id = models.CharField(max_length=50)
    punch_time = models.DateTimeField(default=timezone.now)
    punch_type = models.CharField(max_length=10, choices=[("in","Check-In"),("out","Check-Out")], default="in")
    matched_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="biometric_logs")
    matched_student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="biometric_logs")
    matched_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name="biometric_logs")
    is_matched = models.BooleanField(default=False, help_text="True if biometric_id matched an enrolled person")
    is_imported_to_attendance = models.BooleanField(default=False)
    imported_at = models.DateTimeField(null=True, blank=True)
    raw_payload = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-punch_time"]
        indexes = [models.Index(fields=["device", "-punch_time"])]


class RFIDCard(models.Model):
    """RFID card inventory — issued to students / staff."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="rfid_cards")
    card_number = models.CharField(max_length=50, unique=True)
    issued_to_student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="rfid_cards")
    issued_to_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name="rfid_cards")
    issued_on = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    last_used = models.DateTimeField(null=True, blank=True)
    notes = models.CharField(max_length=300, blank=True)
