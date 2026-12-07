from django.urls import path
from . import views

app_name = "payroll"

urlpatterns = [
    path("", views.home, name="home"),
    path("payslips/", views.payslip_list, name="payslip_list"),
    path("payslips/<int:pk>/", views.payslip_detail, name="payslip_detail"),
    path("run/", views.run_payroll, name="run_payroll"),
]
