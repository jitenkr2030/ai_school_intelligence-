from django.urls import path
from . import views

app_name = "procurement"
urlpatterns = [
    path("", views.home, name="home"),
    path("vendors/new/", views.vendor_create, name="vendor_create"),
    path("vendors/<int:pk>/", views.vendor_detail, name="vendor_detail"),
    path("pos/<int:pk>/", views.po_detail, name="po_detail"),
]
