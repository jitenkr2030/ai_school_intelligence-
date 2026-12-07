from django.urls import path
from . import views

app_name = "website"
urlpatterns = [
    path("", views.home, name="home"),
    path("pages/new/", views.page_create, name="page_create"),
    path("p/<slug:slug>/", views.public_view, name="public"),
]
