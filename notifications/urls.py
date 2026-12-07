from django.urls import path
from . import views

app_name = "notifications"

urlpatterns = [
    path("", views.home, name="home"),
    path("approve/<int:pk>/", views.approve, name="approve"),
    path("rules/new/", views.rule_create, name="rule_create"),
]
