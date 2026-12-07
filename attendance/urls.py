from django.urls import path
from . import views

app_name = "attendance"

urlpatterns = [
    path("", views.home, name="home"),
    path("mark/", views.mark, name="mark"),
    path("leaves/", views.leaves, name="leaves"),
]
