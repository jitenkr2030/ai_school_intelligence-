"""Survey, Feedback & Satisfaction Intelligence (section 36)."""
from django.db import models
from django.utils import timezone
from tenants.models import School
from users.models import User


class Survey(models.Model):
    class SurveyType(models.TextChoices):
        PARENT = "parent", "Parent Survey"
        STUDENT = "student", "Student Feedback"
        TEACHER = "teacher", "Teacher Feedback"
        STAFF = "staff", "Staff Satisfaction"
        EVENT = "event", "Event Feedback"
        TRANSPORT = "transport", "Transport Feedback"
        CANTEEN = "canteen", "Canteen Feedback"
        INFRASTRUCTURE = "infrastructure", "Infrastructure Feedback"
        COURSE = "course", "Course Feedback"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="surveys")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    survey_type = models.CharField(max_length=20, choices=SurveyType.choices, default=SurveyType.PARENT)
    is_anonymous = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    opens_on = models.DateField(default=timezone.localdate)
    closes_on = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]


class SurveyQuestion(models.Model):
    class QuestionType(models.TextChoices):
        MCQ = "mcq", "Multiple Choice"
        RATING = "rating", "Rating Scale (1-5)"
        TEXT = "text", "Text Response"
        YESNO = "yesno", "Yes / No"

    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()
    question_type = models.CharField(max_length=10, choices=QuestionType.choices, default=QuestionType.RATING)
    options = models.JSONField(default=list, blank=True, help_text="For MCQ: list of option strings")
    is_required = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]


class SurveyResponse(models.Model):
    survey = models.ForeignKey(Survey, on_delete=models.CASCADE, related_name="responses")
    respondent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="survey_responses")
    respondent_label = models.CharField(max_length=200, blank=True, help_text="For anonymous responses")
    submitted_at = models.DateTimeField(default=timezone.now)
    is_anonymous = models.BooleanField(default=False)
    is_resolved = models.BooleanField(default=False, help_text="True if a complaint triggered a resolution")
    resolution_notes = models.TextField(blank=True)


class SurveyAnswer(models.Model):
    response = models.ForeignKey(SurveyResponse, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(SurveyQuestion, on_delete=models.CASCADE)
    text_value = models.TextField(blank=True)
    rating_value = models.PositiveSmallIntegerField(null=True, blank=True, help_text="1-5")
    choice_value = models.CharField(max_length=200, blank=True)
    bool_value = models.BooleanField(null=True, blank=True)


class FeedbackTopic(models.Model):
    """AI-extracted common complaint topic for analytics."""
    survey_type = models.CharField(max_length=20, choices=Survey.SurveyType.choices)
    topic = models.CharField(max_length=200)
    occurrence_count = models.PositiveIntegerField(default=0)
    sentiment_score = models.DecimalField(max_digits=4, decimal_places=2, default=0, help_text="-1.00 to +1.00")
    sample_responses = models.JSONField(default=list, blank=True)
    suggested_action = models.TextField(blank=True)
    last_seen = models.DateTimeField(default=timezone.now)


class Complaint(models.Model):
    """Complaints converted from survey responses or filed directly."""
    class Category(models.TextChoices):
        ACADEMIC = "academic", "Academic"
        TRANSPORT = "transport", "Transport"
        CANTEEN = "canteen", "Canteen"
        INFRASTRUCTURE = "infrastructure", "Infrastructure"
        STAFF = "staff", "Staff Behaviour"
        FEES = "fees", "Fees & Billing"
        OTHER = "other", "Other"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="complaints")
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    description = models.TextField()
    filed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    filed_by_label = models.CharField(max_length=200, blank=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_complaints")
    status = models.CharField(
        max_length=15,
        choices=[("open","Open"),("in_progress","In Progress"),("resolved","Resolved"),("closed","Closed")],
        default="open",
    )
    resolution_notes = models.TextField(blank=True)
    resolved_on = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
