"""Section 43 advanced modules — 17 optional modules combined in one app.

Modules included:
  Sports Management, School House Management, Scholarship Management, Alumni
  Management, Career Counselling, Special Education Support, School Clinic,
  Visitor Management, Parking Management, Energy Management, Solar Management,
  Waste Management, School Store, Uniform Management, Certificate Management,
  Alumni Donations, School Ranking Analytics.
"""
from django.db import models
from django.utils import timezone
from decimal import Decimal
from tenants.models import School
from users.models import User
from students.models import Student


# 1. Sports Management
class Sport(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="sports")
    name = models.CharField(max_length=100)
    coach = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="coached_sports")
    season = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)


class SportsTeam(models.Model):
    sport = models.ForeignKey(Sport, on_delete=models.CASCADE, related_name="teams")
    name = models.CharField(max_length=200)
    students = models.ManyToManyField(Student, related_name="sports_teams", blank=True)
    captain = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="captained_teams")
    created_at = models.DateTimeField(default=timezone.now)


class SportsEvent(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="sports_events")
    name = models.CharField(max_length=200)
    sport = models.ForeignKey(Sport, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField(default=timezone.localdate)
    venue = models.CharField(max_length=200, blank=True)
    result = models.CharField(max_length=50, choices=[("win","Win"),("loss","Loss"),("draw","Draw"),("pending","Pending")], default="pending")
    notes = models.TextField(blank=True)


# 2. House Management
class House(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="houses")
    name = models.CharField(max_length=100)
    color = models.CharField(max_length=50, blank=True)
    motto = models.CharField(max_length=300, blank=True)
    house_master = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="houses_master_of")
    points = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)


class HouseAllocation(models.Model):
    house = models.ForeignKey(House, on_delete=models.CASCADE, related_name="allocations")
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="house_allocation")
    allocated_on = models.DateField(default=timezone.localdate)


class HouseCompetition(models.Model):
    house = models.ForeignKey(House, on_delete=models.CASCADE, related_name="competitions")
    name = models.CharField(max_length=200)
    date = models.DateField(default=timezone.localdate)
    points_awarded = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)


# 3. Scholarship Management
class Scholarship(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="scholarships")
    name = models.CharField(max_length=200)
    eligibility_criteria = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    application_deadline = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


class ScholarshipApplication(models.Model):
    scholarship = models.ForeignKey(Scholarship, on_delete=models.CASCADE, related_name="applications")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="scholarship_applications")
    applied_on = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=15, choices=[("pending","Pending"),("approved","Approved"),("rejected","Rejected")], default="pending")
    awarded_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    renewed = models.BooleanField(default=False)


# 4. Alumni Management
class AlumniProfile(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="alumni")
    name = models.CharField(max_length=200)
    graduation_year = models.PositiveSmallIntegerField()
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    current_occupation = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=100, blank=True)
    linkedin_url = models.URLField(blank=True)
    is_active_member = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)


class AlumniEvent(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="alumni_events")
    title = models.CharField(max_length=200)
    date = models.DateField()
    venue = models.CharField(max_length=200, blank=True)
    attendees = models.ManyToManyField(AlumniProfile, blank=True)
    notes = models.TextField(blank=True)


# 5. Career Counselling
class CareerResource(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="career_resources")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=20, choices=[("article","Article"),("video","Video"),("book","Book"),("link","Link"),("webinar","Webinar")], default="article")
    url = models.URLField(blank=True)
    tags = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class CareerCounsellingSession(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="career_sessions")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="career_sessions")
    counsellor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="counselled_sessions")
    session_date = models.DateField(default=timezone.localdate)
    topics_discussed = models.TextField(blank=True)
    recommendations = models.TextField(blank=True)
    next_steps = models.TextField(blank=True)


# 6. Special Education Support
class SpecialEducationPlan(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="special_ed_plans")
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="special_ed_plan")
    diagnosis = models.CharField(max_length=200, blank=True)
    accommodations = models.TextField(blank=True, help_text="Authorized accommodations (extra time, scribe, etc.)")
    support_team = models.ManyToManyField(User, blank=True)
    last_reviewed = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


# 7. School Clinic
class ClinicVisit(models.Model):
    """Restricted-access medical record. Only authorized staff can view."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="clinic_visits")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="clinic_visits")
    visit_date = models.DateTimeField(default=timezone.now)
    symptoms = models.TextField(blank=True)
    treatment_given = models.TextField(blank=True)
    medications_administered = models.TextField(blank=True)
    referred_to_hospital = models.BooleanField(default=False)
    parent_notified = models.BooleanField(default=False)
    attended_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="clinic_attendance")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-visit_date"]


# 8. Visitor Management
class Visitor(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="visitors")
    name = models.CharField(max_length=200)
    organization = models.CharField(max_length=200, blank=True)
    purpose = models.CharField(max_length=200)
    visiting = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="hosted_visitors", help_text="Host staff member")
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    in_time = models.DateTimeField(default=timezone.now)
    out_time = models.DateTimeField(null=True, blank=True)
    is_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_visitors")
    photo = models.ImageField(upload_to="visitor_photos/", null=True, blank=True)
    notes = models.TextField(blank=True)


# 9. Parking Management
class ParkingSpot(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="parking_spots")
    spot_number = models.CharField(max_length=20)
    zone = models.CharField(max_length=50, blank=True)
    is_occupied = models.BooleanField(default=False)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="parking_spots")


class VehicleRegistration(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="vehicles")
    owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="vehicles")
    registration_number = models.CharField(max_length=50, unique=True)
    vehicle_type = models.CharField(max_length=20, choices=[("car","Car"),("bike","Bike"),("bus","Bus"),("cycle","Cycle")], default="car")
    parking_spot = models.ForeignKey(ParkingSpot, on_delete=models.SET_NULL, null=True, blank=True, related_name="vehicles")
    is_active = models.BooleanField(default=True)


# 10. Energy Management
class EnergyReading(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="energy_readings")
    reading_date = models.DateField(default=timezone.localdate)
    electricity_kwh = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    water_litres = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notes = models.CharField(max_length=300, blank=True)


# 11. Solar Management
class SolarGeneration(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="solar_generation")
    date = models.DateField(default=timezone.localdate)
    kwh_generated = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    kwh_consumed = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    kwh_exported = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    savings_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)


# 12. Waste Management
class WasteRecord(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="waste_records")
    date = models.DateField(default=timezone.localdate)
    waste_type = models.CharField(max_length=30, choices=[("biodegradable","Biodegradable"),("recyclable","Recyclable"),("e-waste","E-Waste"),("hazardous","Hazardous"),("general","General")], default="general")
    weight_kg = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    disposal_method = models.CharField(max_length=100, blank=True)
    vendor = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)


# 13. School Store
class StoreItem(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="store_items")
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=50, choices=[("uniform","Uniform"),("book","Book"),("stationery","Stationery"),("supplies","Supplies")], default="stationery")
    sku = models.CharField(max_length=30, blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    stock_qty = models.PositiveIntegerField(default=0)


class StoreSale(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="store_sales")
    item = models.ForeignKey(StoreItem, on_delete=models.PROTECT, related_name="sales")
    quantity = models.PositiveIntegerField(default=1)
    sale_date = models.DateField(default=timezone.localdate)
    buyer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="store_purchases")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)


# 14. Uniform Management
class UniformItem(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="uniform_items")
    name = models.CharField(max_length=200)
    sizes = models.CharField(max_length=200, blank=True, help_text="Comma-separated sizes")
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    stock_by_size = models.JSONField(default=dict, blank=True, help_text="Map size → qty")


class UniformOrder(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="uniform_orders")
    item = models.ForeignKey(UniformItem, on_delete=models.PROTECT)
    size = models.CharField(max_length=20)
    quantity = models.PositiveIntegerField(default=1)
    order_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=15, choices=[("pending","Pending"),("delivered","Delivered"),("returned","Returned")], default="pending")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)


# 15. Certificate Management
class Certificate(models.Model):
    class CertificateType(models.TextChoices):
        BONAFIDE = "bonafide", "Bonafide Certificate"
        TRANSFER = "transfer", "Transfer Certificate"
        CHARACTER = "character", "Character Certificate"
        CONDUCT = "conduct", "Conduct Certificate"
        TRANSIT = "transit", "Transit Certificate"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="certificates")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="certificates")
    certificate_type = models.CharField(max_length=20, choices=CertificateType.choices, default=CertificateType.BONAFIDE)
    certificate_number = models.CharField(max_length=50, unique=True)
    issued_on = models.DateField(default=timezone.localdate)
    issued_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="issued_certificates")
    purpose = models.CharField(max_length=300, blank=True)
    is_digital = models.BooleanField(default=True)
    signed_pdf = models.FileField(upload_to="certificates/", null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


# 16. Alumni Donations
class Donation(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="donations")
    donor_name = models.CharField(max_length=200)
    donor_email = models.EmailField(blank=True)
    donor_alumni = models.ForeignKey(AlumniProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="donations")
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    donation_date = models.DateField(default=timezone.localdate)
    payment_mode = models.CharField(max_length=15, choices=[("upi","UPI"),("bank","Bank"),("cheque","Cheque"),("cash","Cash")], default="upi")
    receipt_number = models.CharField(max_length=50, blank=True)
    purpose = models.CharField(max_length=300, blank=True, help_text="Restricted / general / specific campaign")
    is_tax_deductible = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)


class DonationCampaign(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="donation_campaigns")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    collected_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    starts_on = models.DateField(default=timezone.localdate)
    ends_on = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)


# 17. School Ranking Analytics
class RankingRecord(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="ranking_records")
    year = models.PositiveSmallIntegerField()
    ranking_type = models.CharField(max_length=50, help_text="Internal / Board / Magazine")
    rank = models.PositiveIntegerField()
    score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    criteria = models.JSONField(default=dict, blank=True, help_text="Map of criteria → score")
    source = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
