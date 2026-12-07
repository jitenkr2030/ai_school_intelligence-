from django.urls import path
from . import views

app_name = "saas_admin"

urlpatterns = [
    path("", views.home, name="home"),
    path("schools/new/", views.school_create, name="school_create"),
    path("schools/<int:pk>/", views.school_detail, name="school_detail"),
    path("subscriptions/", views.subscriptions, name="subscriptions"),
    path("support/", views.support, name="support"),
]
