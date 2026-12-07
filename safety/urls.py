from django.urls import path
from . import views

app_name = "safety"

urlpatterns = [
    path("", views.home, name="home"),
    path("incidents/new/", views.incident_create, name="incident_create"),
    path("incidents/<int:pk>/", views.incident_detail, name="incident_detail"),
]
