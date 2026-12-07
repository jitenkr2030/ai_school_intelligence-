"""School Documents & Workflow Management — section 30 of blueprint."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from students.models import Student
from staff.models import Employee


class DocumentCategory(models.TextChoices):
    STUDENT = "student", "Student"
    STAFF = "staff", "Staff"
    ADMISSION = "admission", "Admission"
    CERTIFICATE = "certificate", "Certificate"
    CIRCULAR = "circular", "Circular / Notice"
    POLICY = "policy", "Policy"
    CONTRACT = "contract", "Contract"
    VENDOR = "vendor", "Vendor"
    FINANCIAL = "financial", "Financial"
    EXAM = "exam", "Examination"
    SAFETY = "safety", "Safety"
    COMPLIANCE = "compliance", "Compliance"


class Document(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="documents")
    category = models.CharField(max_length=20, choices=DocumentCategory.choices, default=DocumentCategory.CIRCULAR)
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to="documents/", null=True, blank=True)
    version = models.CharField(max_length=20, default="1.0")
    expires_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    linked_student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="docs")
    linked_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True, related_name="docs")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class DocumentVersion(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="versions")
    version = models.CharField(max_length=20)
    file = models.FileField(upload_to="document_versions/", null=True, blank=True)
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-uploaded_at"]
