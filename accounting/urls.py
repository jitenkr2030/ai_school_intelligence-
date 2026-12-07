from django.urls import path
from . import views

app_name = "accounting"
urlpatterns = [
    path("", views.home, name="home"),
    path("journal/", views.journal_entries, name="journal"),
    path("vouchers/payment/", views.payment_vouchers, name="payment_vouchers"),
    path("vouchers/receipt/", views.receipt_vouchers, name="receipt_vouchers"),
    path("bank/", views.bank_transactions, name="bank"),
    path("gst/", views.gst_filings, name="gst"),
    path("export/<str:target>/", views.export, name="export"),
]
