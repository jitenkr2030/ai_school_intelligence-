"""Procurement & Vendor views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum
from django.utils import timezone
from django.contrib import messages
from users.decorators import module_required
from .models import Vendor, PurchaseRequisition, PurchaseOrder, GoodsReceipt, VendorInvoice, RFQ, VendorQuotation


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    vendors = Vendor.objects.filter(school=school)
    requisitions_all = PurchaseRequisition.objects.filter(school=school).order_by("-created_at")
    requisitions = requisitions_all[:20]
    pos_all = PurchaseOrder.objects.filter(school=school).order_by("-order_date")
    pos = pos_all[:20]
    pending_reqs = requisitions_all.filter(status="pending").count()
    open_pos = pos_all.exclude(status__in=["received", "cancelled"]).count()
    total_po_value = PurchaseOrder.objects.filter(school=school).aggregate(t=Sum("grand_total"))["t"] or 0
    return render(request, "procurement/home.html", {
        "vendors": vendors, "requisitions": requisitions, "pos": pos,
        "vendor_count": vendors.count(), "pending_reqs": pending_reqs, "open_pos": open_pos,
        "total_po_value": total_po_value,
    })


@module_required("dashboard")
def vendor_detail(request, pk):
    school = _school(request)
    vendor = get_object_or_404(Vendor, pk=pk, school=school)
    pos = vendor.purchase_orders.all()
    invoices = vendor.invoices.all()
    return render(request, "procurement/vendor_detail.html", {
        "vendor": vendor, "pos": pos, "invoices": invoices,
    })


@module_required("dashboard")
def po_detail(request, pk):
    school = _school(request)
    po = get_object_or_404(PurchaseOrder, pk=pk, school=school)
    items = po.items.all()
    grns = po.grns.all()
    return render(request, "procurement/po_detail.html", {"po": po, "items": items, "grns": grns})


@module_required("dashboard")
def vendor_create(request):
    school = _school(request)
    if request.method == "POST":
        v = Vendor.objects.create(
            school=school, name=request.POST.get("name"),
            contact_person=request.POST.get("contact_person", ""),
            phone=request.POST.get("phone", ""), email=request.POST.get("email", ""),
            gstin=request.POST.get("gstin", ""), address=request.POST.get("address", ""),
            category=request.POST.get("category", ""),
        )
        messages.success(request, f"Vendor '{v.name}' created.")
        return redirect("procurement:vendor_detail", pk=v.pk)
    return render(request, "procurement/vendor_form.html", {})
