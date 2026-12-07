from django.urls import path
from . import views

app_name = "async_tasks"
urlpatterns = [
    path("", views.home, name="home"),
]
