from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
from tenants.models import School, Branch


# ---- Role constants from the blueprint (20 roles) ----
ROLES = [
    ("super_admin", "SaaS Super Admin"),
    ("owner", "School Owner"),
    ("chairman", "Chairman / Trustee"),
    ("principal", "Principal"),
    ("vice_principal", "Vice Principal"),
    ("administrator", "School Administrator"),
    ("accountant", "Accountant"),
    ("admission_manager", "Admission Manager"),
    ("teacher", "Teacher"),
    ("class_teacher", "Class Teacher"),
    ("hod", "HOD"),
    ("transport_manager", "Transport Manager"),
    ("librarian", "Librarian"),
    ("lab_incharge", "Lab In-charge"),
    ("hr_manager", "HR Manager"),
    ("security_officer", "Security Officer"),
    ("parent", "Parent"),
    ("student", "Student"),
    ("auditor", "Auditor"),
    ("staff", "Staff"),
]
ROLE_CHOICES = [(k, v) for k, v in ROLES]
ROLE_SET = {k for k, _ in ROLES}

# Module-level permission map (role -> set of module codes it can access)
MODULES = [
    ("dashboard", "Dashboards"),
    ("students", "Students"),
    ("academics", "Academics"),
    ("attendance", "Attendance"),
    ("fees", "Fees"),
    ("staff", "Staff & HR"),
    ("payroll", "Payroll"),
    ("admissions", "Admissions"),
    ("transport", "Transport"),
    ("safety", "Safety"),
    ("ai_assistant", "AI Assistant"),
    ("saas_admin", "SaaS Admin"),
    ("reports", "Reports & BI"),
    ("library", "Library"),
    ("notifications", "Notifications"),
    ("documents", "Documents"),
    ("lms", "LMS"),
    ("lab", "Laboratories"),
    ("canteen", "Canteen"),
    ("hostel", "Hostel"),
    ("procurement", "Procurement"),
    ("accounting", "Accounting"),
    ("compliance", "Compliance"),
    ("surveys", "Surveys"),
    ("website", "Website"),
    ("gps_tracking", "GPS Tracking"),
    ("biometric", "Biometric"),
    ("edge_ai", "Edge AI"),
    ("predictive_analytics", "Predictive Analytics"),
    ("api_platform", "API Platform"),
    ("async_tasks", "Async Tasks"),
    ("rag_ai", "RAG AI"),
    ("extras", "Extras (Sports/House/etc)"),
]

# Default access matrix. Tunable per-school via RolePermission overrides.
DEFAULT_ROLE_ACCESS = {
    "super_admin": {m for m, _ in MODULES},
    "owner": {"dashboard","students","fees","staff","payroll","admissions","reports","ai_assistant","documents","accounting","predictive_analytics","compliance","extras"},
    "chairman": {"dashboard","students","fees","staff","reports","ai_assistant","documents","accounting","predictive_analytics","compliance","extras"},
    "principal": {m for m, _ in MODULES if m not in ("saas_admin","api_platform")},
    "vice_principal": {"dashboard","students","academics","attendance","staff","reports","ai_assistant","library","documents","notifications","lms","lab","hostel","surveys","compliance","extras"},
    "administrator": {m for m, _ in MODULES if m not in ("saas_admin","payroll","api_platform")},
    "accountant": {"dashboard","fees","reports","accounting"},
    "admission_manager": {"dashboard","admissions","reports","website"},
    "teacher": {"dashboard","students","academics","attendance","ai_assistant","library","lms","lab"},
    "class_teacher": {"dashboard","students","academics","attendance","ai_assistant","library","lms","lab"},
    "hod": {"dashboard","students","academics","attendance","staff","reports","ai_assistant","library","lms","lab"},
    "transport_manager": {"dashboard","transport","reports","gps_tracking","biometric"},
    "librarian": {"dashboard","students","library","reports"},
    "lab_incharge": {"dashboard","students","reports","lab"},
    "hr_manager": {"dashboard","staff","payroll","reports","documents","extras"},
    "security_officer": {"dashboard","safety","transport","notifications","biometric","edge_ai","gps_tracking"},
    "parent": {"dashboard","students","fees","attendance","transport","library","notifications","surveys","website"},
    "student": {"dashboard","students","academics","attendance","library","lms"},
    "auditor": {"dashboard","fees","staff","payroll","reports","documents","accounting","compliance"},
    "staff": {"dashboard","students","documents"},
}


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("role", "super_admin")
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra)


class User(AbstractUser):
    """Custom user — school-scoped, role-driven."""

    username = None
    email = models.EmailField(unique=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, null=True, blank=True, related_name="users")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="users")
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default="staff")
    phone = models.CharField(max_length=30, blank=True)
    photo = models.ImageField(upload_to="user_photos/", null=True, blank=True)
    is_two_factor_enabled = models.BooleanField(default=False)
    last_active = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    def __str__(self):
        return f"{self.get_full_name() or self.email} ({self.get_role_display()})"

    @property
    def display_name(self):
        return self.get_full_name() or self.email

    @property
    def is_super_admin(self):
        return self.role == "super_admin" or self.is_superuser

    @property
    def is_school_user(self):
        return self.school_id is not None and not self.is_super_admin

    def has_module_access(self, module_code):
        if self.is_super_admin:
            return True
        if not self.school_id:
            return False
        access = DEFAULT_ROLE_ACCESS.get(self.role, set())
        return module_code in access


class RolePermission(models.Model):
    """Optional per-school override of default role access."""

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="role_overrides")
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    allowed_modules = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("school", "role")]

    def __str__(self):
        return f"{self.school.code} – {self.role}"


class LoginHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="login_history")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    success = models.BooleanField(default=True)
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-timestamp"]


class AuditLog(models.Model):
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=200)
    target_model = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=50, blank=True)
    detail = models.TextField(blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-timestamp"]
