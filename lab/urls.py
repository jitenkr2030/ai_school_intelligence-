from django.urls import path
from . import views

app_name = "lab"
urlpatterns = [
    path("", views.home, name="home"),
    path("<int:pk>/", views.lab_detail, name="detail"),
]
