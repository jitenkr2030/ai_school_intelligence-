from django.urls import path
from . import views

app_name = "transport"

urlpatterns = [
    path("", views.home, name="home"),
    path("buses/", views.bus_list, name="bus_list"),
    path("routes/", views.route_list, name="route_list"),
    path("routes/<int:pk>/", views.route_detail, name="route_detail"),
    path("trips/new/", views.trip_create, name="trip_create"),
]
