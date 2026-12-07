"""Accounting views — chart of accounts, journals, vouchers, GST, exports."""
import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, HttpResponseNotAllowed
from django.db.models import Sum
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from .models import ChartOfAccount, JournalEntry, PaymentVoucher, ReceiptVoucher, BankTransaction, GSTFiling, AccountingExport


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    today = timezone.localdate()
    accounts = ChartOfAccount.objects.filter(school=school)
    journal_count = JournalEntry.objects.filter(school=school).count()
    payments_total = PaymentVoucher.objects.filter(school=school, payment_date__year=today.year).aggregate(t=Sum("amount"))["t"] or 0
    receipts_total = ReceiptVoucher.objects.filter(school=school, receipt_date__year=today.year).aggregate(t=Sum("amount"))["t"] or 0
    unreconciled = BankTransaction.objects.filter(school=school, is_reconciled=False).count()
    exports = AccountingExport.objects.filter(school=school).order_by("-created_at")[:10]
    return render(request, "accounting/home.html", {
        "accounts": accounts, "journal_count": journal_count,
        "payments_total": payments_total, "receipts_total": receipts_total,
        "unreconciled": unreconciled, "exports": exports,
    })


@module_required("dashboard")
def journal_entries(request):
    school = _school(request)
    entries = JournalEntry.objects.filter(school=school).order_by("-entry_date", "-created_at")[:200]
    return render(request, "accounting/journal.html", {"entries": entries})


@module_required("dashboard")
def payment_vouchers(request):
    school = _school(request)
    vouchers = PaymentVoucher.objects.filter(school=school).order_by("-payment_date")
    return render(request, "accounting/vouchers.html", {"vouchers": vouchers, "kind": "Payment"})


@module_required("dashboard")
def receipt_vouchers(request):
    school = _school(request)
    vouchers = ReceiptVoucher.objects.filter(school=school).order_by("-receipt_date")
    return render(request, "accounting/vouchers.html", {"vouchers": vouchers, "kind": "Receipt"})


@module_required("dashboard")
def bank_transactions(request):
    school = _school(request)
    txns = BankTransaction.objects.filter(school=school).order_by("-transaction_date")[:200]
    return render(request, "accounting/bank.html", {"txns": txns})


@module_required("dashboard")
def gst_filings(request):
    school = _school(request)
    filings = GSTFiling.objects.filter(school=school).order_by("-period_year", "-period_month")
    return render(request, "accounting/gst.html", {"filings": filings})


@module_required("dashboard")
def export(request, target):
    """Export journals to Tally / Zoho / QuickBooks / CSV.

    For TallyPrime: produces a TDL-compatible CSV. For others: standard CSV.
    """
    school = _school(request)
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    from_date = request.POST.get("from_date")
    to_date = request.POST.get("to_date")
    entries = JournalEntry.objects.filter(school=school, entry_date__gte=from_date, entry_date__lte=to_date)
    response = HttpResponse(content_type="text/csv")
    fname = f"{target}_export_{from_date}_to_{to_date}.csv"
    response["Content-Disposition"] = f'attachment; filename="{fname}"'
    writer = csv.writer(response)
    if target == "tally":
        writer.writerow(["Date", "VoucherNo", "VoucherType", "Ledger", "Debit", "Credit", "Narration"])
        for e in entries:
            writer.writerow([e.entry_date, e.voucher_number, e.voucher_type, e.account.name, e.debit, e.credit, e.narration])
    elif target == "zoho":
        writer.writerow(["Date", "Voucher Number", "Account", "Debit", "Credit", "Description"])
        for e in entries:
            writer.writerow([e.entry_date, e.voucher_number, e.account.name, e.debit, e.credit, e.description])
    elif target == "quickbooks":
        writer.writerow(["TxnDate", "DocNumber", "Account", "Debit", "Credit", "Description"])
        for e in entries:
            writer.writerow([e.entry_date, e.voucher_number, e.account.name, e.debit, e.credit, e.description])
    else:  # csv
        writer.writerow(["Date", "VoucherNo", "Type", "Account", "Debit", "Credit", "Description", "Narration"])
        for e in entries:
            writer.writerow([e.entry_date, e.voucher_number, e.voucher_type, e.account.name, e.debit, e.credit, e.description, e.narration])
    # Log export
    AccountingExport.objects.create(
        school=school, target=target, from_date=from_date, to_date=to_date,
        voucher_count=entries.count(), file_name=fname, created_by=request.user,
    )
    return response
