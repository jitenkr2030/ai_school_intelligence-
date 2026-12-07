"""Extras views — 17 advanced modules."""
from django.shortcuts import render
from django.db.models import Sum, Count
from users.decorators import module_required
from .models import (
    Sport, SportsTeam, SportsEvent, House, HouseAllocation, HouseCompetition,
    Scholarship, ScholarshipApplication, AlumniProfile, AlumniEvent,
    CareerResource, CareerCounsellingSession, SpecialEducationPlan,
    ClinicVisit, Visitor, ParkingSpot, VehicleRegistration,
    EnergyReading, SolarGeneration, WasteRecord, StoreItem, StoreSale,
    UniformItem, UniformOrder, Certificate, Donation, DonationCampaign,
    RankingRecord,
)


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    cards = [
        ("Sports", Sport.objects.filter(school=school).count(), "extras:sports"),
        ("Houses", House.objects.filter(school=school).count(), "extras:houses"),
        ("Scholarships", Scholarship.objects.filter(school=school).count(), "extras:scholarships"),
        ("Alumni", AlumniProfile.objects.filter(school=school).count(), "extras:alumni"),
        ("Career Resources", CareerResource.objects.filter(school=school).count(), "extras:career"),
        ("Special Education Plans", SpecialEducationPlan.objects.filter(school=school).count(), "extras:special_ed"),
        ("Clinic Visits", ClinicVisit.objects.filter(school=school).count(), "extras:clinic"),
        ("Visitors", Visitor.objects.filter(school=school).count(), "extras:visitors"),
        ("Parking Spots", ParkingSpot.objects.filter(school=school).count(), "extras:parking"),
        ("Energy Readings", EnergyReading.objects.filter(school=school).count(), "extras:energy"),
        ("Solar Records", SolarGeneration.objects.filter(school=school).count(), "extras:solar"),
        ("Waste Records", WasteRecord.objects.filter(school=school).count(), "extras:waste"),
        ("Store Items", StoreItem.objects.filter(school=school).count(), "extras:store"),
        ("Uniform Items", UniformItem.objects.filter(school=school).count(), "extras:uniforms"),
        ("Certificates Issued", Certificate.objects.filter(school=school).count(), "extras:certificates"),
        ("Donations", Donation.objects.filter(school=school).aggregate(t=Sum("amount"))["t"] or 0, "extras:donations"),
        ("Rankings", RankingRecord.objects.filter(school=school).count(), "extras:rankings"),
    ]
    return render(request, "extras/home.html", {"cards": cards})


def _simple_list_view(model, label):
    """Generate a generic list view closure for a model."""
    def view(request):
        school = _school(request)
        if not school:
            return render(request, "dashboard/no_school.html")
        items = model.objects.filter(school=school) if hasattr(model, "_meta") and any(f.name=="school" for f in model._meta.get_fields()) else model.objects.all()
        return render(request, "extras/simple.html", {"items": items, "label": label})
    return view


# Generate views for each module
sports = _simple_list_view(Sport, "Sports")
houses = _simple_list_view(House, "Houses")
scholarships = _simple_list_view(Scholarship, "Scholarships")
alumni = _simple_list_view(AlumniProfile, "Alumni Profiles")
career = _simple_list_view(CareerResource, "Career Resources")
special_ed = _simple_list_view(SpecialEducationPlan, "Special Education Plans")
clinic = _simple_list_view(ClinicVisit, "Clinic Visits")
visitors = _simple_list_view(Visitor, "Visitors")
parking = _simple_list_view(ParkingSpot, "Parking Spots")
energy = _simple_list_view(EnergyReading, "Energy Readings")
solar = _simple_list_view(SolarGeneration, "Solar Generation")
waste = _simple_list_view(WasteRecord, "Waste Records")
store = _simple_list_view(StoreItem, "Store Items")
uniforms = _simple_list_view(UniformItem, "Uniform Items")
certificates = _simple_list_view(Certificate, "Certificates Issued")
donations = _simple_list_view(Donation, "Donations")
rankings = _simple_list_view(RankingRecord, "School Rankings")
