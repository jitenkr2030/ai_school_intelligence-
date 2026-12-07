"""API Platform & Developer Ecosystem (section 41).

OAuth2 client registry, API keys, webhooks, rate-limit counters, dev accounts,
integration sandbox, API usage dashboard, error response logs.
"""
import secrets
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


def _generate_client_id():
    return secrets.token_urlsafe(32)


def _generate_client_secret():
    return secrets.token_urlsafe(48)


def _generate_api_key():
    return "sk_" + secrets.token_urlsafe(32)


def _generate_webhook_secret():
    return secrets.token_urlsafe(32)


class OAuthClient(models.Model):
    """OAuth2 client credentials for third-party integrators."""
    class GrantType(models.TextChoices):
        AUTH_CODE = "authorization_code", "Authorization Code"
        CLIENT_CREDS = "client_credentials", "Client Credentials"
        REFRESH = "refresh_token", "Refresh Token"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="oauth_clients", null=True, blank=True)
    client_id = models.CharField(max_length=80, unique=True, default=_generate_client_id)
    client_secret = models.CharField(max_length=200, default=_generate_client_secret)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    redirect_uris = models.JSONField(default=list, blank=True)
    grant_types = models.JSONField(default=list, blank=True)
    scopes = models.JSONField(default=list, blank=True, help_text="read:students, write:fees etc.")
    is_active = models.BooleanField(default=True)
    rate_limit_per_min = models.PositiveIntegerField(default=60)
    created_at = models.DateTimeField(default=timezone.now)


class APIKey(models.Model):
    """Simple API key (alternative to OAuth) for integrations."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="api_keys")
    name = models.CharField(max_length=200)
    key = models.CharField(max_length=100, unique=True, default=_generate_api_key)
    scopes = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    expires_on = models.DateField(null=True, blank=True)
    last_used = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class APIUsageLog(models.Model):
    """Per-request log — used for usage dashboard + rate-limit counters."""
    api_key = models.ForeignKey(APIKey, on_delete=models.SET_NULL, null=True, blank=True, related_name="usage_logs")
    oauth_client = models.ForeignKey(OAuthClient, on_delete=models.SET_NULL, null=True, blank=True, related_name="usage_logs")
    endpoint = models.CharField(max_length=200)
    method = models.CharField(max_length=10, default="GET")
    status_code = models.PositiveSmallIntegerField(default=200)
    response_time_ms = models.PositiveIntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    error_message = models.CharField(max_length=500, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [models.Index(fields=["api_key", "-timestamp"])]


class Webhook(models.Model):
    """Outgoing webhook — payload sent to registered endpoint on event."""
    class Event(models.TextChoices):
        STUDENT_ADMITTED = "student.admitted", "Student Admitted"
        STUDENT_ABSENT = "student.absent", "Student Marked Absent"
        FEE_RECEIVED = "fee.received", "Fee Payment Received"
        FEE_DUE = "fee.due", "Fee Due"
        INCIDENT_OPEN = "incident.open", "Incident Opened"
        CAMERA_OFFLINE = "camera.offline", "Camera Offline"
        ENQUIRY_NEW = "enquiry.new", "New Enquiry"
        BUS_DELAYED = "bus.delayed", "Bus Delayed"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="webhooks")
    target_url = models.URLField()
    event = models.CharField(max_length=30, choices=Event.choices, default=Event.FEE_RECEIVED)
    is_active = models.BooleanField(default=True)
    secret = models.CharField(max_length=200, default=_generate_webhook_secret, help_text="HMAC signing secret")
    created_at = models.DateTimeField(default=timezone.now)


class WebhookDelivery(models.Model):
    webhook = models.ForeignKey(Webhook, on_delete=models.CASCADE, related_name="deliveries")
    payload = models.JSONField(default=dict)
    response_status = models.PositiveSmallIntegerField(default=0)
    response_body = models.TextField(blank=True)
    delivered_at = models.DateTimeField(default=timezone.now)
    is_success = models.BooleanField(default=False)


class DeveloperAccount(models.Model):
    """Developer account for the API ecosystem."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="developer_account")
    company = models.CharField(max_length=200, blank=True)
    is_sandbox = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)


class IntegrationModule(models.Model):
    """Catalog of integration modules (Tally, Zoho, GPS providers, biometric etc.)."""
    class Category(models.TextChoices):
        ERP = "erp", "School ERP"
        LMS = "lms", "Learning Management"
        ACCOUNTING = "accounting", "Accounting Software"
        CCTV = "cctv", "CCTV Provider"
        PAYMENT = "payment", "Payment Gateway"
        GPS = "gps", "GPS Provider"
        BIOMETRIC = "biometric", "Biometric Manufacturer"
        COMMUNICATION = "communication", "Communication"
        GOV = "gov", "Government Data"

    name = models.CharField(max_length=200)
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.ERP)
    description = models.TextField(blank=True)
    setup_instructions = models.TextField(blank=True)
    is_official = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
