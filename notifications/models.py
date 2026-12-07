"""Notification & Automation Engine — section 31 of blueprint."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class NotificationTemplate(models.Model):
    """Reusable message templates for notification rules."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="notification_templates")
    name = models.CharField(max_length=200)
    channel = models.CharField(
        max_length=15,
        choices=[("email", "Email"), ("sms", "SMS"), ("whatsapp", "WhatsApp"), ("push", "Push"), ("in_app", "In-App")],
        default="in_app",
    )
    subject = models.CharField(max_length=300, blank=True)
    body = models.TextField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]


class AutomationRule(models.Model):
    """Trigger → action rules for the automation engine."""

    class Trigger(models.TextChoices):
        STUDENT_ABSENT = "student_absent", "Student Absent"
        FEE_DUE = "fee_due", "Fee Due"
        FEE_RECEIVED = "fee_received", "Fee Received"
        BUS_DELAYED = "bus_delayed", "Bus Delayed"
        CAMERA_OFFLINE = "camera_offline", "Camera Offline"
        MAINTENANCE_REQUEST = "maintenance_request", "Maintenance Request"
        STAFF_ABSENT = "staff_absent", "Staff Absent"
        EXAM_APPROACHING = "exam_approaching", "Exam Approaching"
        DOCUMENT_EXPIRING = "document_expiring", "Document Expiring"
        PENDING_APPROVAL = "pending_approval", "Pending Approval"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="automation_rules")
    name = models.CharField(max_length=200)
    trigger = models.CharField(max_length=30, choices=Trigger.choices)
    target = models.CharField(max_length=50, help_text="parent / staff / security_admin / etc.")
    template = models.ForeignKey(NotificationTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]


class Notification(models.Model):
    """Actual notification log — one row per sent notification."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="notifications")
    recipient = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="notifications")
    recipient_label = models.CharField(max_length=200, blank=True, help_text="e.g. parent phone +91...")
    channel = models.CharField(max_length=15, choices=NotificationTemplate._meta.get_field("channel").choices, default="in_app")
    subject = models.CharField(max_length=300, blank=True)
    body = models.TextField()
    triggered_by_rule = models.ForeignKey(AutomationRule, on_delete=models.SET_NULL, null=True, blank=True)
    delivery_status = models.CharField(
        max_length=20,
        choices=[("pending", "Pending"), ("sent", "Sent"), ("delivered", "Delivered"), ("failed", "Failed")],
        default="sent",
    )
    acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-sent_at"]


class ApprovalWorkflow(models.Model):
    """Multi-level approval requests (section 30)."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="approvals")
    workflow_type = models.CharField(
        max_length=30,
        choices=[
            ("admission", "Admission Approval"),
            ("fee_concession", "Fee Concession"),
            ("expense", "Expense Approval"),
            ("purchase", "Purchase Approval"),
            ("leave", "Leave Approval"),
            ("student_transfer", "Student Transfer"),
            ("timetable_change", "Timetable Change"),
            ("vendor", "Vendor Approval"),
            ("maintenance", "Maintenance Approval"),
            ("refund", "Refund Approval"),
            ("document_verification", "Document Verification"),
        ],
    )
    target_id = models.CharField(max_length=50, blank=True, help_text="ID of the record being approved")
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_requests")
    description = models.CharField(max_length=300)
    status = models.CharField(
        max_length=15,
        choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"), ("escalated", "Escalated")],
        default="pending",
    )
    decided_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approval_decisions")
    decided_on = models.DateTimeField(null=True, blank=True)
    decision_notes = models.TextField(blank=True)
    escalation_due = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
