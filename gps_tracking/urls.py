from django.urls import path
from . import views

app_name = "gps_tracking"
urlpatterns = [
    path("", views.home, name="home"),
    path("buses/<int:pk>/", views.bus_track, name="bus_track"),
    path("boarding/", views.boarding, name="boarding"),
    path("deviations/", views.deviations, name="deviations"),
]
