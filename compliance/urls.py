from django.urls import path
from . import views

app_name = "compliance"
urlpatterns = [
    path("", views.home, name="home"),
    path("calendar/", views.calendar, name="calendar"),
]
