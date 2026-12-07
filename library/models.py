"""Library Management — section 17 of blueprint."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from students.models import Student


class Book(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="books")
    title = models.CharField(max_length=300)
    author = models.CharField(max_length=200, blank=True)
    publisher = models.CharField(max_length=200, blank=True)
    isbn = models.CharField(max_length=20, blank=True)
    category = models.CharField(max_length=100, blank=True)
    accession_number = models.CharField(max_length=50)
    edition = models.CharField(max_length=50, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    is_digital = models.BooleanField(default=False)
    ebook_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "accession_number")]
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} – {self.accession_number}"


class BookIssue(models.Model):
    class Status(models.TextChoices):
        ISSUED = "issued", "Issued"
        RETURNED = "returned", "Returned"
        OVERDUE = "overdue", "Overdue"
        LOST = "lost", "Lost"

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="issues")
    issued_to_student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="library_issues")
    issued_to_staff = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="library_issues")
    issue_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    return_date = models.DateField(null=True, blank=True)
    fine_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ISSUED)
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="library_issues_made")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-issue_date"]


class Reservation(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reservations")
    reserved_by = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True)
    reserved_at = models.DateTimeField(default=timezone.now)
    fulfilled = models.BooleanField(default=False)
