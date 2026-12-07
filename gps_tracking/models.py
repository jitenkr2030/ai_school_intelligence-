"""Real-time GPS Bus Tracking (section 13 advanced).

Tracks bus GPS positions, generates simulated movement for demo, computes delays
and route deviations. Uses a position log + current location lookup.
"""
from django.db import models
from django.utils import timezone
from decimal import Decimal
from tenants.models import School
from transport.models import Bus, Route, Trip, RouteStop


class BusGPSPosition(models.Model):
    """Time-series GPS positions of a bus — one row per ping."""
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="gps_positions")
    trip = models.ForeignKey(Trip, on_delete=models.SET_NULL, null=True, blank=True, related_name="gps_positions")
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    speed_kmph = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    heading = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Bearing 0-360")
    distance_from_start_km = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    distance_to_next_stop_km = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    next_stop = models.ForeignKey(RouteStop, on_delete=models.SET_NULL, null=True, blank=True, related_name="approaching_positions")
    is_delayed = models.BooleanField(default=False)
    delay_minutes = models.PositiveIntegerField(default=0)
    is_off_route = models.BooleanField(default=False)
    recorded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-recorded_at"]
        indexes = [models.Index(fields=["bus", "-recorded_at"])]


class RouteDeviationAlert(models.Model):
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="route_deviations")
    trip = models.ForeignKey(Trip, on_delete=models.SET_NULL, null=True, blank=True)
    expected_lat = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    expected_lng = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    actual_lat = models.DecimalField(max_digits=10, decimal_places=7)
    actual_lng = models.DecimalField(max_digits=10, decimal_places=7)
    deviation_meters = models.PositiveIntegerField(default=0, help_text="Meters from expected route")
    severity = models.CharField(max_length=10, choices=[("low","Low"),("medium","Medium"),("high","High")], default="medium")
    is_resolved = models.BooleanField(default=False)
    resolved_notes = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class BoardingEvent(models.Model):
    """RFID/QR boarding events for students."""
    class EventType(models.TextChoices):
        BOARD = "board", "Boarded"
        ALIGHT = "alight", "Alighted"

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="boarding_events")
    trip = models.ForeignKey(Trip, on_delete=models.SET_NULL, null=True, blank=True, related_name="boarding_events")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="boarding_events")
    stop = models.ForeignKey(RouteStop, on_delete=models.SET_NULL, null=True, blank=True)
    event_type = models.CharField(max_length=10, choices=EventType.choices, default=EventType.BOARD)
    verification_method = models.CharField(
        max_length=15,
        choices=[("rfid","RFID"),("qr","QR Code"),("manual","Manual"),("parent_confirm","Parent Pickup")],
        default="rfid",
    )
    is_verified = models.BooleanField(default=True)
    timestamp = models.DateTimeField(default=timezone.now)
    notes = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-timestamp"]


class ParentPickupConfirmation(models.Model):
    """For drop-off: parent confirms they picked up the child."""
    boarding_event = models.OneToOneField(BoardingEvent, on_delete=models.CASCADE, related_name="pickup_confirmation")
    confirmed_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True)
    confirmed_at = models.DateTimeField(default=timezone.now)
    is_no_show = models.BooleanField(default=False, help_text="True if expected parent did not pick up")
    notes = models.CharField(max_length=300, blank=True)
