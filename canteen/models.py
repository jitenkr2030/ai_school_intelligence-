"""Canteen & Food Management (section 19)."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User
from students.models import Student


class CanteenVendor(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="canteen_vendors")
    name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    gstin = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    created_at = models.DateTimeField(default=timezone.now)


class MenuItem(models.Model):
    class Category(models.TextChoices):
        BREAKFAST = "breakfast", "Breakfast"
        LUNCH = "lunch", "Lunch"
        SNACKS = "snacks", "Snacks"
        BEVERAGES = "beverages", "Beverages"
        COMBO = "combo", "Combo Meal"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="menu_items")
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.LUNCH)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_veg = models.BooleanField(default=True)
    ingredients = models.TextField(blank=True)
    calories = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)


class DailyMenu(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="daily_menus")
    date = models.DateField(default=timezone.localdate)
    menu_items = models.ManyToManyField(MenuItem, blank=True)
    vendor = models.ForeignKey(CanteenVendor, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "date")]
        ordering = ["-date"]


class MealSubscription(models.Model):
    class Subscriber(models.TextChoices):
        STUDENT = "student", "Student"
        STAFF = "staff", "Staff"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="meal_subscriptions")
    subscriber_type = models.CharField(max_length=10, choices=Subscriber.choices, default=Subscriber.STUDENT)
    student = models.ForeignKey(Student, on_delete=models.SET_NULL, null=True, blank=True, related_name="meal_subscriptions")
    staff = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="meal_subscriptions")
    plan = models.CharField(max_length=30, choices=[("monthly","Monthly"),("quarterly","Quarterly"),("annual","Annual")], default="monthly")
    fee_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    subscribed_on = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(default=timezone.now)


class CanteenSale(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="canteen_sales")
    date = models.DateField(default=timezone.localdate)
    menu_item = models.ForeignKey(MenuItem, on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    payment_mode = models.CharField(max_length=10, choices=[("cash","Cash"),("upi","UPI"),("card","Card"),("wallet","Wallet")], default="cash")
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class FoodWastageRecord(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="food_wastage_records")
    date = models.DateField(default=timezone.localdate)
    meal_type = models.CharField(max_length=15, choices=MenuItem.Category.choices, default=MenuItem.Category.LUNCH)
    prepared_qty = models.PositiveIntegerField(default=0)
    consumed_qty = models.PositiveIntegerField(default=0)
    wasted_qty = models.PositiveIntegerField(default=0)
    wasted_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)


class FoodComplaint(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="food_complaints")
    date = models.DateField(default=timezone.localdate)
    complaint_text = models.TextField()
    filed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    resolved = models.BooleanField(default=False)
    resolution_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
