from django.urls import path
from . import views

app_name = "api_platform"
urlpatterns = [
    path("", views.home, name="home"),
    path("docs/", views.docs, name="docs"),
]
