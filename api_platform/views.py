"""API Platform views."""
from django.shortcuts import render
from users.decorators import module_required
from .models import OAuthClient, APIKey, APIUsageLog, Webhook, WebhookDelivery, DeveloperAccount, IntegrationModule


def _school(request):
    return getattr(request, "school", None)


@module_required("saas_admin")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    oauth_clients = OAuthClient.objects.filter(school=school)
    api_keys = APIKey.objects.filter(school=school)
    usage_logs = APIUsageLog.objects.filter(api_key__school=school).order_by("-timestamp")[:50]
    webhooks = Webhook.objects.filter(school=school)
    dev_accounts = DeveloperAccount.objects.filter(user__school=school)
    integrations = IntegrationModule.objects.all()
    return render(request, "api_platform/home.html", {
        "oauth_clients": oauth_clients, "api_keys": api_keys,
        "usage_logs": usage_logs, "webhooks": webhooks,
        "dev_accounts": dev_accounts, "integrations": integrations,
    })


@module_required("saas_admin")
def docs(request):
    """Static OpenAPI docs page — describes available endpoints."""
    return render(request, "api_platform/docs.html", {})
