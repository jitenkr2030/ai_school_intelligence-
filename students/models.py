from django.db import models
from django.utils import timezone
from tenants.models import School, Branch, AcademicYear
from users.models import User


class Class(models.Model):
    """Grade level, e.g. Grade 8."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="classes")
    name = models.CharField(max_length=50, help_text="e.g. Grade 8 / Class VIII")
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "name")]
        ordering = ["order", "name"]

    def __str__(self):
        return f"{self.school.code} – {self.name}"


class Section(models.Model):
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=30, help_text="e.g. A, B, C")
    capacity = models.PositiveIntegerField(default=40)
    class_teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="homeroom_sections")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("class_obj", "name")]
        ordering = ["name"]

    def __str__(self):
        return f"{self.class_obj.name} – {self.name}"

    @property
    def school(self):
        return self.class_obj.school


class Student(models.Model):
    """Core student record — multi-tenant scoped."""

    class Status(models.TextChoices):
        ENQUIRY = "enquiry", "Enquiry"
        APPLICANT = "applicant", "Applicant"
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        TRANSFERRED = "transferred", "Transferred"
        WITHDRAWN = "withdrawn", "Withdrawn"
        ALUMNI = "alumni", "Alumni"

    class Gender(models.TextChoices):
        M = "M", "Male"
        F = "F", "Female"
        O = "O", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="students")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    admission_number = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    gender = models.CharField(max_length=1, choices=Gender.choices, default="M")
    date_of_birth = models.DateField(null=True, blank=True)
    admission_date = models.DateField(null=True, blank=True)
    class_obj = models.ForeignKey(Class, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    roll_number = models.CharField(max_length=20, blank=True)
    blood_group = models.CharField(max_length=10, blank=True)
    nationality = models.CharField(max_length=50, default="Indian")
    religion = models.CharField(max_length=50, blank=True)
    caste = models.CharField(max_length=50, blank=True)
    address_line1 = models.CharField(max_length=300, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    emergency_contact_name = models.CharField(max_length=200, blank=True)
    emergency_contact_phone = models.CharField(max_length=30, blank=True)
    previous_school = models.CharField(max_length=300, blank=True)
    previous_class = models.CharField(max_length=50, blank=True)
    photo = models.ImageField(upload_to="student_photos/", null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)
    linked_user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="student_profile")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["admission_number"]

    def __str__(self):
        return f"{self.admission_number} – {self.full_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def age(self):
        if self.date_of_birth:
            today = timezone.localdate()
            return today.year - self.date_of_birth.year - (
                (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
            )
        return None


class Guardian(models.Model):
    """Parent / guardian records — a student can have multiple."""

    class Relation(models.TextChoices):
        FATHER = "father", "Father"
        MOTHER = "mother", "Mother"
        GUARDIAN = "guardian", "Guardian"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="guardians")
    name = models.CharField(max_length=200)
    relation = models.CharField(max_length=20, choices=Relation.choices, default="father")
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    occupation = models.CharField(max_length=200, blank=True)
    annual_income = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    address_line1 = models.CharField(max_length=300, blank=True)
    city = models.CharField(max_length=100, blank=True)
    is_primary = models.BooleanField(default=False)
    linked_user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-is_primary", "name"]

    def __str__(self):
        return f"{self.name} ({self.get_relation_display()}) – {self.student.full_name}"


class StudentDocument(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=100, help_text="Birth certificate / Transfer certificate / etc.")
    file_name = models.CharField(max_length=300)
    file = models.FileField(upload_to="student_documents/", null=True, blank=True)
    notes = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.student.admission_number} – {self.document_type}"


class MedicalRecord(models.Model):
    """Restricted-access medical information."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="medical_records")
    condition = models.CharField(max_length=200)
    notes = models.TextField(blank=True)
    allergies = models.CharField(max_length=300, blank=True)
    medications = models.CharField(max_length=300, blank=True)
    recorded_at = models.DateField(null=True, blank=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-recorded_at"]


class StudentStatusChange(models.Model):
    """Lifecycle audit trail — promotions, transfers, withdrawals."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="status_changes")
    from_status = models.CharField(max_length=20)
    to_status = models.CharField(max_length=20)
    reason = models.CharField(max_length=300, blank=True)
    notes = models.TextField(blank=True)
    effective_date = models.DateField()
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-effective_date"]
