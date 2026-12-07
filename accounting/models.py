"""School Accounting & Expense Management (section 23) — India-specific with Tally/Zoho/QuickBooks export."""
from django.db import models
from django.utils import timezone
from decimal import Decimal
from tenants.models import School
from users.models import User
from fees.models import Expense


class ChartOfAccount(models.Model):
    """India-style chart of accounts (groups + ledgers)."""
    class AccountType(models.TextChoices):
        ASSET = "asset", "Asset"
        LIABILITY = "liability", "Liability"
        EQUITY = "equity", "Equity"
        INCOME = "income", "Income"
        EXPENSE = "expense", "Expense"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="accounts")
    code = models.CharField(max_length=30)
    name = models.CharField(max_length=200)
    account_type = models.CharField(max_length=15, choices=AccountType.choices, default=AccountType.EXPENSE)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children")
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [("school", "code")]


class JournalEntry(models.Model):
    """Double-entry journal entry — one row per debit/credit."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="journal_entries")
    voucher_number = models.CharField(max_length=50)
    voucher_type = models.CharField(
        max_length=15,
        choices=[("journal","Journal"),("payment","Payment"),("receipt","Receipt"),("contra","Contra"),("sales","Sales"),("purchase","Purchase")],
        default="journal",
    )
    entry_date = models.DateField(default=timezone.localdate)
    account = models.ForeignKey(ChartOfAccount, on_delete=models.PROTECT, related_name="journal_entries")
    description = models.CharField(max_length=300, blank=True)
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    narration = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class PaymentVoucher(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="payment_vouchers")
    voucher_number = models.CharField(max_length=50)
    payment_date = models.DateField(default=timezone.localdate)
    payee = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_mode = models.CharField(max_length=15, choices=[("cash","Cash"),("bank","Bank Transfer"),("cheque","Cheque"),("upi","UPI")], default="bank")
    reference_no = models.CharField(max_length=200, blank=True)
    description = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class ReceiptVoucher(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="receipt_vouchers")
    voucher_number = models.CharField(max_length=50)
    receipt_date = models.DateField(default=timezone.localdate)
    payer = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_mode = models.CharField(max_length=15, choices=[("cash","Cash"),("bank","Bank Transfer"),("cheque","Cheque"),("upi","UPI"),("card","Card")], default="cash")
    reference_no = models.CharField(max_length=200, blank=True)
    description = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class BankTransaction(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="bank_transactions")
    bank_account = models.CharField(max_length=50, blank=True)
    transaction_date = models.DateField(default=timezone.localdate)
    description = models.CharField(max_length=300)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_credit = models.BooleanField(default=True, help_text="True=credit (deposit), False=debit (withdrawal)")
    balance_after = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    imported_at = models.DateTimeField(default=timezone.now)


class GSTFiling(models.Model):
    """GST return filing records."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="gst_filings")
    period_month = models.PositiveSmallIntegerField()
    period_year = models.PositiveSmallIntegerField()
    return_type = models.CharField(max_length=10, choices=[("GSTR1","GSTR-1"),("GSTR3B","GSTR-3B"),("GSTR9","GSTR-9")], default="GSTR3B")
    taxable_value = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    output_gst = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    input_tax_credit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_payable = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    filed_on = models.DateField(null=True, blank=True)
    ack_number = models.CharField(max_length=100, blank=True)
    is_filed = models.BooleanField(default=False)


class AccountingExport(models.Model):
    """Export logs to Tally / Zoho Books / QuickBooks / Busy / Marg."""
    class Target(models.TextChoices):
        TALLY = "tally", "TallyPrime"
        ZOHO = "zoho", "Zoho Books"
        QUICKBOOKS = "quickbooks", "QuickBooks"
        BUSY = "busy", "BUSY"
        MARG = "marg", "Marg"
        CSV = "csv", "Generic CSV"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="accounting_exports")
    target = models.CharField(max_length=15, choices=Target.choices, default=Target.TALLY)
    from_date = models.DateField()
    to_date = models.DateField()
    voucher_count = models.PositiveIntegerField(default=0)
    file_name = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
