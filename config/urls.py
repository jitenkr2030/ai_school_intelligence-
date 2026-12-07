"""Main URL configuration."""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from users.views import login_view, logout_view, profile_view
from dashboard.views import role_dashboard


urlpatterns = [
    path("admin/", admin.site.urls),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("profile/", profile_view, name="profile"),
    path("403/", TemplateView.as_view(template_name="403.html"), name="forbidden"),
    path("", role_dashboard, name="home"),
    path("dashboard/", include("dashboard.urls")),
    path("students/", include("students.urls")),
    path("academics/", include("academics.urls")),
    path("attendance/", include("attendance.urls")),
    path("fees/", include("fees.urls")),
    path("staff/", include("staff.urls")),
    path("payroll/", include("payroll.urls")),
    path("admissions/", include("admissions.urls")),
    path("transport/", include("transport.urls")),
    path("safety/", include("safety.urls")),
    path("ai-assistant/", include("ai_assistant.urls")),
    path("saas-admin/", include("saas_admin.urls")),
    path("notifications/", include("notifications.urls")),
    path("reports/", include("reports.urls")),
    path("library/", include("library.urls")),
    path("documents/", include("documents.urls")),
    # Production-grade modules
    path("lms/", include("lms.urls")),
    path("labs/", include("lab.urls")),
    path("canteen/", include("canteen.urls")),
    path("hostel/", include("hostel.urls")),
    path("procurement/", include("procurement.urls")),
    path("accounting/", include("accounting.urls")),
    path("compliance/", include("compliance.urls")),
    path("surveys/", include("surveys.urls")),
    path("website/", include("website.urls")),
    path("gps-tracking/", include("gps_tracking.urls")),
    path("biometric/", include("biometric.urls")),
    path("edge-ai/", include("edge_ai.urls")),
    path("predictive-analytics/", include("predictive_analytics.urls")),
    path("api-platform/", include("api_platform.urls")),
    path("async-tasks/", include("async_tasks.urls")),
    path("rag-ai/", include("rag_ai.urls")),
    path("extras/", include("extras.urls")),
    # Mobile API (REST endpoints for parent/student/teacher apps)
    path("api-mobile/", include("mobile_api.urls")),
]

# Serve static files in development
from django.conf import settings
from django.conf.urls.static import static

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / "static")
