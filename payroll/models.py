from django.db import models
from django.utils import timezone
from decimal import Decimal
from tenants.models import School
from users.models import User
from staff.models import Employee


class SalaryStructure(models.Model):
    """Per-employee salary components."""
    employee = models.OneToOneField(Employee, on_delete=models.CASCADE, related_name="salary_structure")
    basic = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    hra = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="House Rent Allowance")
    da = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Dearness Allowance")
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    medical_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    special_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pf_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Provident Fund")
    esi_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="ESI")
    tax_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="TDS")
    effective_from = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    @property
    def gross(self):
        return sum(Decimal(getattr(self, f)) or Decimal(0) for f in (
            "basic", "hra", "da", "transport_allowance", "medical_allowance", "special_allowance"
        ))

    @property
    def total_deductions(self):
        return sum(Decimal(getattr(self, f)) or Decimal(0) for f in (
            "pf_deduction", "esi_deduction", "tax_deduction"
        ))

    @property
    def net(self):
        return self.gross - self.total_deductions


class Payslip(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="payslips")
    month = models.PositiveSmallIntegerField(help_text="1-12")
    year = models.PositiveSmallIntegerField()
    basic = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    hra = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    da = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    medical_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    special_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    pf_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    esi_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tax_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    overtime = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.DRAFT)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="payroll_approvals")
    approved_on = models.DateField(null=True, blank=True)
    paid_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("employee", "month", "year")]
        ordering = ["-year", "-month"]

    @property
    def gross(self):
        return sum(Decimal(getattr(self, f)) or Decimal(0) for f in (
            "basic", "hra", "da", "transport_allowance", "medical_allowance", "special_allowance", "overtime"
        ))

    @property
    def total_deductions(self):
        return sum(Decimal(getattr(self, f)) or Decimal(0) for f in (
            "pf_deduction", "esi_deduction", "tax_deduction"
        ))

    @property
    def net(self):
        return self.gross - self.total_deductions


class PayrollRun(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PROCESSING = "processing", "Processing"
        COMPLETED = "completed", "Completed"
        PAID = "paid", "Paid"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="payroll_runs")
    month = models.PositiveSmallIntegerField()
    year = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.DRAFT)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    payslip_count = models.PositiveIntegerField(default=0)
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    processed_on = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "month", "year")]
        ordering = ["-year", "-month"]
