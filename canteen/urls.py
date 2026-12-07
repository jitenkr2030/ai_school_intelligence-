from django.urls import path
from . import views

app_name = "canteen"
urlpatterns = [
    path("", views.home, name="home"),
    path("sales/", views.sales, name="sales"),
    path("wastage/", views.wastage, name="wastage"),
]
