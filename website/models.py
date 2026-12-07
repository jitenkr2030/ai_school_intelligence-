"""School Website & Digital Presence Management (section 35)."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class WebsitePage(models.Model):
    """Static page on the school's public website."""
    class PageType(models.TextChoices):
        HOME = "home", "Homepage"
        ABOUT = "about", "About"
        INFRASTRUCTURE = "infra", "Infrastructure"
        FACULTY = "faculty", "Faculty Directory"
        ACADEMICS = "academics", "Academic Information"
        ADMISSIONS = "admissions", "Admissions"
        FEES = "fees", "Fee Information"
        NEWS = "news", "News & Announcements"
        EVENTS = "events", "Events & Activities"
        GALLERY = "gallery", "Photo Gallery"
        CONTACT = "contact", "Contact"
        CAREERS = "careers", "Careers / Recruitment"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="website_pages")
    page_type = models.CharField(max_length=15, choices=PageType.choices, default=PageType.OTHER)
    slug = models.SlugField()
    title = models.CharField(max_length=300)
    body_html = models.TextField(blank=True, help_text="HTML body for public page")
    seo_title = models.CharField(max_length=300, blank=True)
    seo_description = models.CharField(max_length=500, blank=True)
    seo_keywords = models.CharField(max_length=300, blank=True)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("school", "slug")]


class NewsArticle(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="news_articles")
    title = models.CharField(max_length=300)
    body = models.TextField()
    image = models.ImageField(upload_to="news_images/", null=True, blank=True)
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    published_at = models.DateTimeField(default=timezone.now)
    is_featured = models.BooleanField(default=False)
    views = models.PositiveIntegerField(default=0)


class Event(models.Model):
    """School event — visible to parents/public."""
    class Category(models.TextChoices):
        ANNUAL = "annual", "Annual Function"
        SPORTS = "sports", "Sports Event"
        CULTURAL = "cultural", "Cultural Event"
        COMPETITION = "competition", "Competition"
        EXHIBITION = "exhibition", "Science Exhibition"
        TRIP = "trip", "Educational Trip"
        PTM = "ptm", "Parent-Teacher Meeting"
        WORKSHOP = "workshop", "Workshop / Training"
        CLUB = "club", "Club Activity"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="school_events")
    title = models.CharField(max_length=300)
    category = models.CharField(max_length=15, choices=Category.choices, default=Category.ANNUAL)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    venue = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    budget = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_public = models.BooleanField(default=True)
    requires_parent_consent = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)


class EventRegistration(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="event_registrations")
    registered_at = models.DateTimeField(default=timezone.now)
    attended = models.BooleanField(default=False)
    certificate_issued = models.BooleanField(default=False)


class PhotoGallery(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="gallery_photos")
    title = models.CharField(max_length=200)
    image = models.ImageField(upload_to="gallery/")
    description = models.CharField(max_length=300, blank=True)
    event = models.ForeignKey(Event, on_delete=models.SET_NULL, null=True, blank=True, related_name="photos")
    uploaded_at = models.DateTimeField(default=timezone.now)


class VideoGallery(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="gallery_videos")
    title = models.CharField(max_length=200)
    youtube_url = models.URLField(blank=True)
    description = models.CharField(max_length=300, blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)


class WebsiteEnquiry(models.Model):
    """Admission enquiry submitted from public website."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="website_enquiries")
    student_first_name = models.CharField(max_length=100)
    student_last_name = models.CharField(max_length=100, blank=True)
    parent_name = models.CharField(max_length=200)
    parent_email = models.EmailField()
    parent_phone = models.CharField(max_length=30)
    class_applying = models.CharField(max_length=50, blank=True)
    message = models.TextField(blank=True)
    source = models.CharField(max_length=50, default="website", help_text="Source campaign / landing page")
    submitted_at = models.DateTimeField(default=timezone.now)
    is_converted = models.BooleanField(default=False)


class CampaignTracking(models.Model):
    """Digital marketing intelligence — campaign + landing page analytics."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="campaigns")
    campaign_name = models.CharField(max_length=200)
    source = models.CharField(max_length=50, help_text="utm_source / referrer")
    medium = models.CharField(max_length=50, blank=True, help_text="utm_medium")
    landing_page = models.URLField(blank=True)
    visits = models.PositiveIntegerField(default=0)
    enquiries = models.PositiveIntegerField(default=0)
    conversions = models.PositiveIntegerField(default=0)
    conversion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(default=timezone.now)
