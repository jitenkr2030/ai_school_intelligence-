from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class Department(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="departments")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, blank=True)
    hod = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="headed_departments")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "name")]
        ordering = ["name"]

    def __str__(self):
        return f"{self.school.code} – {self.name}"


class Designation(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="designations")
    name = models.CharField(max_length=100)
    level = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "name")]
        ordering = ["level", "name"]


class Employee(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ON_LEAVE = "on_leave", "On Leave"
        SUSPENDED = "suspended", "Suspended"
        RESIGNED = "resigned", "Resigned"
        RETIRED = "retired", "Retired"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="employees")
    employee_id = models.CharField(max_length=50)
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="employee_profile")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100, blank=True)
    designation = models.ForeignKey(Designation, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees")
    joining_date = models.DateField(null=True, blank=True)
    exit_date = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, default="M")
    date_of_birth = models.DateField(null=True, blank=True)
    qualification = models.CharField(max_length=200, blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0)
    previous_employer = models.CharField(max_length=300, blank=True)
    employment_type = models.CharField(
        max_length=20,
        choices=[("permanent", "Permanent"), ("contract", "Contract"), ("visiting", "Visiting"), ("probation", "Probation")],
        default="permanent",
    )
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    address_line1 = models.CharField(max_length=300, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)
    is_teacher = models.BooleanField(default=False)
    subjects = models.CharField(max_length=300, blank=True, help_text="Comma-separated subjects")
    photo = models.ImageField(upload_to="employee_photos/", null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("school", "employee_id")]
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return f"{self.employee_id} – {self.full_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class StaffAttendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        ABSENT = "absent", "Absent"
        LEAVE = "leave", "On Leave"
        WORK_FROM_HOME = "wfh", "Work From Home"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PRESENT)
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    source = models.CharField(max_length=20, default="manual", help_text="manual/biometric/rfid")
    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        unique_together = [("employee", "date")]
        ordering = ["-date"]


class StaffLeave(models.Model):
    class LeaveType(models.TextChoices):
        CASUAL = "casual", "Casual Leave"
        SICK = "sick", "Sick Leave"
        EARNED = "earned", "Earned Leave"
        MATERNITY = "maternity", "Maternity Leave"
        UNPAID = "unpaid", "Unpaid Leave"

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="staff_leaves")
    leave_type = models.CharField(max_length=15, choices=LeaveType.choices, default=LeaveType.CASUAL)
    from_date = models.DateField()
    to_date = models.DateField()
    reason = models.CharField(max_length=300)
    status = models.CharField(
        max_length=15,
        choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")],
        default="pending",
    )
    applied_on = models.DateTimeField(default=timezone.now)
    decided_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    decided_on = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-applied_on"]
