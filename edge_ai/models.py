"""Advanced Camera & Edge AI Management (section 40).

Edge device registry + AI model versioning + camera-specific model config +
human-feedback loop. Event workflow lives here (and references safety.CameraAlert).
"""
from django.db import models
from django.utils import timezone
from tenants.models import School
from safety.models import Camera, CameraAlert


class EdgeDevice(models.Model):
    """Edge compute appliance (NVIDIA Jetson / Raspberry Pi / etc.)."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="edge_devices")
    name = models.CharField(max_length=200)
    hostname = models.CharField(max_length=200, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    mac_address = models.CharField(max_length=20, blank=True)
    location = models.CharField(max_length=200, blank=True)
    cpu = models.CharField(max_length=100, blank=True)
    memory_gb = models.PositiveSmallIntegerField(default=4)
    gpu = models.CharField(max_length=100, blank=True)
    is_online = models.BooleanField(default=False)
    last_heartbeat = models.DateTimeField(null=True, blank=True)
    firmware_version = models.CharField(max_length=50, blank=True)
    managed_cameras = models.ManyToManyField(Camera, related_name="edge_devices", blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class AIModel(models.Model):
    """Registered AI model used for camera event detection."""
    class Task(models.TextChoices):
        OBJECT_DETECTION = "object_detection", "Object Detection"
        PERSON_COUNT = "person_count", "Anonymous Person Counting"
        CROWD_DENSITY = "crowd_density", "Crowd Density"
        FALL_DETECTION = "fall_detection", "Fall Detection"
        FIRE_SMOKE = "fire_smoke", "Fire / Smoke"
        INTRUSION = "intrusion", "Intrusion"
        QUEUE_LENGTH = "queue_length", "Queue Length"
        OCCUPANCY = "occupancy", "Occupancy Estimation"

    name = models.CharField(max_length=200)
    task = models.CharField(max_length=20, choices=Task.choices, default=Task.PERSON_COUNT)
    version = models.CharField(max_length=20)
    framework = models.CharField(max_length=50, default="onnx", help_text="onnx/tensorrt/pytorch")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


class EdgeModelDeployment(models.Model):
    """Model deployed to a specific edge device."""
    edge_device = models.ForeignKey(EdgeDevice, on_delete=models.CASCADE, related_name="deployments")
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name="deployments")
    deployed_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    config = models.JSONField(default=dict, blank=True, help_text="Camera-specific thresholds etc.")
    notes = models.TextField(blank=True)


class CameraModelConfig(models.Model):
    """Per-camera AI model configuration — confidence thresholds etc."""
    camera = models.ForeignKey(Camera, on_delete=models.CASCADE, related_name="ai_configs")
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name="camera_configs")
    confidence_threshold = models.DecimalField(max_digits=4, decimal_places=2, default=0.7, help_text="0.00-1.00")
    is_enabled = models.BooleanField(default=True)
    false_positive_count = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)


class ModelHumanFeedback(models.Model):
    """Human reviewer rates the alert correctness — feeds model improvement."""
    alert = models.OneToOneField(CameraAlert, on_delete=models.CASCADE, related_name="feedback")
    is_true_positive = models.BooleanField(default=True, help_text="True if the alert was correct")
    reviewer = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class ModelPerformanceReport(models.Model):
    """Aggregated performance metric for a model."""
    model = models.ForeignKey(AIModel, on_delete=models.CASCADE, related_name="performance_reports")
    period_start = models.DateField()
    period_end = models.DateField()
    total_alerts = models.PositiveIntegerField(default=0)
    true_positives = models.PositiveIntegerField(default=0)
    false_positives = models.PositiveIntegerField(default=0)
    precision = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    recall = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class OfflineEventBuffer(models.Model):
    """Events buffered on the edge when offline — synced when network returns."""
    edge_device = models.ForeignKey(EdgeDevice, on_delete=models.CASCADE, related_name="offline_buffer")
    camera = models.ForeignKey(Camera, on_delete=models.SET_NULL, null=True, blank=True)
    event_payload = models.JSONField(default=dict)
    buffered_at = models.DateTimeField(default=timezone.now)
    synced_at = models.DateTimeField(null=True, blank=True)
    is_synced = models.BooleanField(default=False)
