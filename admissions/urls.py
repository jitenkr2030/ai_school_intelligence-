from django.urls import path
from . import views

app_name = "admissions"

urlpatterns = [
    path("", views.home, name="home"),
    path("new/", views.enquiry_create, name="enquiry_create"),
    path("<int:pk>/", views.enquiry_detail, name="enquiry_detail"),
]
