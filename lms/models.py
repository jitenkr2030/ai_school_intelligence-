"""LMS — Digital Learning & Course Management (section 34)."""
from django.db import models
from django.utils import timezone
from tenants.models import School, AcademicYear
from users.models import User
from academics.models import Subject, Class


class Course(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="courses")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses")
    class_obj = models.ForeignKey(Class, on_delete=models.SET_NULL, null=True, blank=True, related_name="courses")
    instructor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="taught_courses")
    cover_image = models.ImageField(upload_to="course_covers/", null=True, blank=True)
    is_published = models.BooleanField(default=False)
    enrollment_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]


class LearningModule(models.Model):
    """Chapter / topic inside a course."""
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["order", "id"]


class LessonResource(models.Model):
    """A video/PDF/document inside a module."""
    class ResourceType(models.TextChoices):
        VIDEO = "video", "Video Lesson"
        PDF = "pdf", "PDF / Document"
        NOTES = "notes", "Digital Notes"
        QUIZ = "quiz", "Quiz"
        LINK = "link", "External Link"

    module = models.ForeignKey(LearningModule, on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=300)
    resource_type = models.CharField(max_length=10, choices=ResourceType.choices, default=ResourceType.VIDEO)
    file = models.FileField(upload_to="lesson_resources/", null=True, blank=True)
    url = models.URLField(blank=True, help_text="External URL for links / streamed videos")
    text_content = models.TextField(blank=True, help_text="For digital notes")
    duration_min = models.PositiveIntegerField(default=0, help_text="Duration for video/audio")
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    is_reviewed = models.BooleanField(default=False, help_text="Teacher-reviewed before distribution (per blueprint)")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["id"]


class CourseEnrollment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="course_enrollments")
    enrolled_at = models.DateTimeField(default=timezone.now)
    completion_pct = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [("course", "student")]


class Quiz(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="quizzes")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    total_marks = models.PositiveIntegerField(default=10)
    pass_marks = models.PositiveIntegerField(default=5)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]


class QuizQuestion(models.Model):
    """MCQ with one correct option."""
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()
    option_a = models.CharField(max_length=300)
    option_b = models.CharField(max_length=300)
    option_c = models.CharField(max_length=300)
    option_d = models.CharField(max_length=300)
    correct_option = models.CharField(max_length=1, choices=[("A","A"),("B","B"),("C","C"),("D","D")], default="A")
    marks = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["id"]


class QuizAttempt(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="quiz_attempts")
    started_at = models.DateTimeField(default=timezone.now)
    submitted_at = models.DateTimeField(null=True, blank=True)
    answers = models.JSONField(default=dict, help_text="Map of question_id → chosen option letter")
    score = models.PositiveSmallIntegerField(default=0)
    is_passed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-started_at"]


class Assignment(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    assigned_on = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    max_marks = models.PositiveIntegerField(default=100)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_assignments")

    class Meta:
        ordering = ["-due_date"]


class AssignmentSubmission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("students.Student", on_delete=models.CASCADE, related_name="assignment_submissions")
    submitted_at = models.DateTimeField(default=timezone.now)
    submission_text = models.TextField(blank=True)
    file = models.FileField(upload_to="assignment_submissions/", null=True, blank=True)
    marks_awarded = models.PositiveSmallIntegerField(null=True, blank=True)
    teacher_feedback = models.TextField(blank=True)
    is_graded = models.BooleanField(default=False)
    graded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="graded_submissions")

    class Meta:
        unique_together = [("assignment", "student")]
        ordering = ["-submitted_at"]


class AILearningAssistantLog(models.Model):
    """Logs of teacher-reviewed AI learning content / student queries."""
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_logs")
    request_type = models.CharField(max_length=50, help_text="explain/practice_question/review_notes/quiz")
    prompt = models.TextField()
    response = models.TextField()
    is_teacher_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_ai_content")
    created_at = models.DateTimeField(default=timezone.now)
