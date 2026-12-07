from django.db import models
from django.utils import timezone
from decimal import Decimal
from tenants.models import School, AcademicYear
from students.models import Student, Class
from users.models import User


class FeeStructure(models.Model):
    """Class-wise fee structure for an academic year."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="fee_structures")
    class_obj = models.ForeignKey(Class, on_delete=models.SET_NULL, null=True, blank=True, related_name="fee_structures")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)
    admission_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tuition_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    exam_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    library_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    lab_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    activity_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    transport_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    hostel_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    late_fee_per_day = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "class_obj", "academic_year")]

    @property
    def total_annual(self):
        return sum(
            Decimal(getattr(self, f)) or Decimal(0)
            for f in ("admission_fee", "tuition_fee", "exam_fee", "library_fee", "lab_fee", "activity_fee", "transport_fee", "hostel_fee")
        )


class FeeInvoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ISSUED = "issued", "Issued"
        PARTIAL = "partial", "Partial"
        PAID = "paid", "Paid"
        OVERDUE = "overdue", "Overdue"
        CANCELLED = "cancelled", "Cancelled"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="fee_invoices")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fee_invoices")
    invoice_number = models.CharField(max_length=50)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)
    issue_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    admission_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tuition_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    exam_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    library_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    lab_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    activity_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    transport_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    hostel_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    late_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ISSUED)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-issue_date"]

    def __str__(self):
        return f"{self.invoice_number} – {self.student.full_name}"

    @property
    def total_amount(self):
        return sum(Decimal(getattr(self, f)) or Decimal(0) for f in (
            "admission_fee", "tuition_fee", "exam_fee", "library_fee", "lab_fee",
            "activity_fee", "transport_fee", "hostel_fee", "late_fee",
        )) - Decimal(self.discount_amount or 0)

    @property
    def paid_amount(self):
        return sum(self.payments.aggregate(
            t=models.Sum("amount")
        )["t"] or Decimal(0) for _ in [0]) if False else (self.payments.aggregate(
            t=models.Sum("amount")
        )["t"] or Decimal(0))

    @property
    def balance(self):
        return self.total_amount - self.paid_amount


class FeePayment(models.Model):
    class PaymentMode(models.TextChoices):
        CASH = "cash", "Cash"
        UPI = "upi", "UPI"
        CARD = "card", "Card"
        BANK = "bank", "Bank Transfer"
        CHEQUE = "cheque", "Cheque"
        ONLINE = "online", "Online Gateway"

    invoice = models.ForeignKey(FeeInvoice, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_mode = models.CharField(max_length=15, choices=PaymentMode.choices, default=PaymentMode.CASH)
    reference_no = models.CharField(max_length=100, blank=True)
    payment_date = models.DateField(default=timezone.localdate)
    received_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="fee_collections")
    notes = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-payment_date"]


class FeeDiscount(models.Model):
    class DiscountType(models.TextChoices):
        SCHOLARSHIP = "scholarship", "Scholarship"
        SIBLING = "sibling", "Sibling Discount"
        CONCESSION = "concession", "Concession"
        STAFF_WARD = "staff_ward", "Staff Ward"
        OTHER = "other", "Other"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fee_discounts")
    discount_type = models.CharField(max_length=20, choices=DiscountType.choices)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    reason = models.CharField(max_length=300, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    approved_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


class Expense(models.Model):
    class Category(models.TextChoices):
        SALARY = "salary", "Salary"
        TRANSPORT = "transport", "Transport"
        INFRASTRUCTURE = "infrastructure", "Infrastructure"
        MAINTENANCE = "maintenance", "Maintenance"
        PROCUREMENT = "procurement", "Procurement"
        UTILITIES = "utilities", "Utilities"
        MARKETING = "marketing", "Marketing"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="expenses")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    date = models.DateField(default=timezone.localdate)
    description = models.CharField(max_length=300)
    vendor = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-date"]


class Budget(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="budgets")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)
    category = models.CharField(max_length=20, choices=Expense.Category.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "academic_year", "category")]
