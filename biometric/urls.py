from django.urls import path
from . import views

app_name = "biometric"
urlpatterns = [
    path("", views.home, name="home"),
    path("devices/<int:pk>/", views.device_detail, name="device_detail"),
    path("logs/", views.logs, name="logs"),
]
