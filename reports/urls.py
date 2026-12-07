from django.urls import path
from . import views

app_name = "reports"

urlpatterns = [
    path("", views.home, name="home"),
    path("<slug:slug>/", views.view_report, name="view"),
    path("<slug:slug>/export.csv", views.export_csv, name="export_csv"),
]
