from django.urls import path
from . import views

app_name = "hostel"
urlpatterns = [
    path("", views.home, name="home"),
    path("<int:pk>/", views.hostel_detail, name="detail"),
]
