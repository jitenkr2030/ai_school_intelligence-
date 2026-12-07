from django.db import models
from django.utils import timezone
from tenants.models import School
from students.models import Student
from users.models import User


class Bus(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="buses")
    registration_number = models.CharField(max_length=50, unique=True)
    model = models.CharField(max_length=100, blank=True)
    capacity = models.PositiveIntegerField(default=30)
    insurance_expiry = models.DateField(null=True, blank=True)
    permit_expiry = models.DateField(null=True, blank=True)
    fitness_expiry = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["registration_number"]

    def __str__(self):
        return f"{self.registration_number} ({self.school.code})"


class Driver(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="drivers")
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=30, blank=True)
    license_number = models.CharField(max_length=100, blank=True)
    license_expiry = models.DateField(null=True, blank=True)
    address = models.CharField(max_length=300, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]


class Route(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="routes")
    name = models.CharField(max_length=200)
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True, related_name="routes")
    driver = models.ForeignKey(Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name="routes")
    distance_km = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    estimated_duration_min = models.PositiveIntegerField(default=30)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} – {self.school.code}"


class RouteStop(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="stops")
    name = models.CharField(max_length=200)
    arrival_time = models.TimeField(null=True, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]


class StudentRouteAllocation(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="route_allocations")
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="allocations")
    pickup_stop = models.ForeignKey(RouteStop, on_delete=models.SET_NULL, null=True, blank=True, related_name="pickup_allocations")
    drop_stop = models.ForeignKey(RouteStop, on_delete=models.SET_NULL, null=True, blank=True, related_name="drop_allocations")
    fee_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    academic_year = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("student", "route", "academic_year")]


class Trip(models.Model):
    class Direction(models.TextChoices):
        PICKUP = "pickup", "Pickup (Morning)"
        DROP = "drop", "Drop (Evening)"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        DELAYED = "delayed", "Delayed"
        CANCELLED = "cancelled", "Cancelled"

    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="trips")
    direction = models.CharField(max_length=10, choices=Direction.choices, default=Direction.PICKUP)
    trip_date = models.DateField(default=timezone.localdate)
    scheduled_departure = models.DateTimeField(null=True, blank=True)
    actual_departure = models.DateTimeField(null=True, blank=True)
    scheduled_arrival = models.DateTimeField(null=True, blank=True)
    actual_arrival = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.SCHEDULED)
    occupancy = models.PositiveIntegerField(default=0)
    notes = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-trip_date", "-scheduled_departure"]


class Maintenance(models.Model):
    class Type(models.TextChoices):
        PREVENTIVE = "preventive", "Preventive"
        BREAKDOWN = "breakdown", "Breakdown"
        REPAIR = "repair", "Repair"
        SERVICE = "service", "Service"

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="maintenance_records")
    maintenance_type = models.CharField(max_length=15, choices=Type.choices, default=Type.SERVICE)
    date = models.DateField(default=timezone.localdate)
    description = models.CharField(max_length=300)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    vendor = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-date"]
