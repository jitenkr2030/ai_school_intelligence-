"""Hostel & Residential School Management (section 21)."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from students.models import Student


class Hostel(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="hostels")
    name = models.CharField(max_length=200)
    building = models.CharField(max_length=100, blank=True)
    warden = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="hostels_warden_of")
    capacity = models.PositiveIntegerField(default=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "name")]


class HostelFloor(models.Model):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="floors")
    name = models.CharField(max_length=50)
    gender = models.CharField(max_length=1, choices=[("M","Male"),("F","Female"),("O","Other")], default="M")

    class Meta:
        unique_together = [("hostel", "name")]


class HostelRoom(models.Model):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="rooms")
    floor = models.ForeignKey(HostelFloor, on_delete=models.SET_NULL, null=True, blank=True, related_name="rooms")
    room_number = models.CharField(max_length=20)
    capacity = models.PositiveSmallIntegerField(default=2)
    occupied = models.PositiveSmallIntegerField(default=0)
    is_ac = models.BooleanField(default=False)
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = [("hostel", "room_number")]


class HostelBedAllocation(models.Model):
    room = models.ForeignKey(HostelRoom, on_delete=models.CASCADE, related_name="bed_allocations")
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="hostel_allocation")
    bed_number = models.CharField(max_length=10)
    allocated_on = models.DateField(default=timezone.localdate)
    vacated_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


class HostelAttendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="hostel_attendance")
    date = models.DateField(default=timezone.localdate)
    present = models.BooleanField(default=True)
    check_in = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)
    marked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="hostel_att_marked")

    class Meta:
        unique_together = [("student", "date")]


class HostelLeave(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="hostel_leaves")
    from_date = models.DateField()
    to_date = models.DateField()
    reason = models.CharField(max_length=300)
    destination = models.CharField(max_length=300, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=15, choices=[("pending","Pending"),("approved","Approved"),("rejected","Rejected")], default="pending")
    created_at = models.DateTimeField(default=timezone.now)


class HostelVisitor(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="hostel_visitors")
    visitor_name = models.CharField(max_length=200)
    relation = models.CharField(max_length=50, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    visit_date = models.DateTimeField(default=timezone.now)
    in_time = models.DateTimeField(default=timezone.now)
    out_time = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)


class MessMenu(models.Model):
    """Hostel mess menu — daily meal plan."""
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="mess_menus")
    date = models.DateField(default=timezone.localdate)
    breakfast = models.TextField(blank=True)
    lunch = models.TextField(blank=True)
    snacks = models.TextField(blank=True)
    dinner = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = [("hostel", "date")]


class HostelComplaint(models.Model):
    class Category(models.TextChoices):
        ROOM = "room", "Room"
        MESS = "mess", "Mess / Food"
        ELECTRICAL = "electrical", "Electrical"
        PLUMBING = "plumbing", "Plumbing"
        CLEANLINESS = "cleanliness", "Cleanliness"
        OTHER = "other", "Other"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="hostel_complaints")
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.OTHER)
    description = models.TextField()
    status = models.CharField(max_length=15, choices=[("open","Open"),("in_progress","In Progress"),("resolved","Resolved")], default="open")
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_hostel_complaints")
    resolution_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
