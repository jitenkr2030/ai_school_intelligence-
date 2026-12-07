from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from tenants.models import School, AcademicYear
from users.models import User
from students.models import Class, Section, Student


class Subject(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="subjects")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=30, blank=True)
    is_compulsory = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("school", "name")]
        ordering = ["name"]

    def __str__(self):
        return f"{self.school.code} – {self.name}"


class SubjectClass(models.Model):
    """Subject offered for a specific class — links subject to class with full marks config."""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="class_offerings")
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name="subject_classes")
    full_marks = models.PositiveIntegerField(default=100)
    pass_marks = models.PositiveIntegerField(default=33)

    class Meta:
        unique_together = [("subject", "class_obj")]


class SubjectTeacher(models.Model):
    """Maps a teacher to a subject + class + section."""
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_mappings")
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE)
    section = models.ForeignKey(Section, on_delete=models.CASCADE)
    teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="teaching_assignments")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [("subject", "class_obj", "section", "academic_year")]
        ordering = ["class_obj", "section", "subject"]

    def __str__(self):
        return f"{self.subject.name} – {self.class_obj.name}{self.section.name}"


class Period(models.Model):
    """A period slot in the day."""
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="periods")
    name = models.CharField(max_length=30, help_text="e.g. Period 1")
    order = models.PositiveSmallIntegerField(default=1)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_break = models.BooleanField(default=False)

    class Meta:
        unique_together = [("school", "order")]
        ordering = ["order"]


class Timetable(models.Model):
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name="timetable")
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="timetable")
    day_of_week = models.CharField(
        max_length=10,
        choices=[("mon", "Mon"), ("tue", "Tue"), ("wed", "Wed"), ("thu", "Thu"), ("fri", "Fri"), ("sat", "Sat"), ("sun", "Sun")],
    )
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True)
    teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    room = models.CharField(max_length=50, blank=True)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        unique_together = [("class_obj", "section", "day_of_week", "period", "academic_year")]
        ordering = ["day_of_week", "period__order"]


class Exam(models.Model):
    class ExamType(models.TextChoices):
        UNIT_TEST = "unit_test", "Unit Test"
        HALF_YEARLY = "half_yearly", "Half-Yearly"
        ANNUAL = "annual", "Annual"
        PRACTICAL = "practical", "Practical"
        INTERNAL = "internal", "Internal Assessment"
        SUPPLEMENTARY = "supplementary", "Supplementary"

    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="exams")
    name = models.CharField(max_length=200)
    exam_type = models.CharField(max_length=30, choices=ExamType.choices, default=ExamType.UNIT_TEST)
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.SET_NULL, null=True, blank=True, related_name="exams")
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name="exams")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.name} – {self.class_obj.name} ({self.exam_type})"


class ExamSubject(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="subjects_in_exam")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    exam_date = models.DateField(null=True, blank=True)
    max_marks = models.PositiveIntegerField(default=100)
    pass_marks = models.PositiveIntegerField(default=33)

    class Meta:
        unique_together = [("exam", "subject")]


class Mark(models.Model):
    """A single student's marks for a single subject in an exam."""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="marks")
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="marks")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    marks_obtained = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    grade = models.CharField(max_length=5, blank=True)
    remarks = models.CharField(max_length=300, blank=True)
    entered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    entered_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("student", "exam", "subject")]
        ordering = ["student", "subject"]

    @property
    def percentage(self):
        if self.marks_obtained is None:
            return None
        max_marks = self.exam.subjects_in_exam.filter(subject=self.subject).first()
        if not max_marks or not max_marks.max_marks:
            return None
        return (self.marks_obtained / max_marks.max_marks) * 100

    @property
    def is_pass(self):
        max_marks = self.exam.subjects_in_exam.filter(subject=self.subject).first()
        if not max_marks or self.marks_obtained is None:
            return None
        return self.marks_obtained >= max_marks.pass_marks


class Homework(models.Model):
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, related_name="homework")
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="homework", null=True, blank=True)
    subject = models.ForeignKey(Subject, on_delete=models.SET_NULL, null=True, blank=True)
    teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="homework_assigned")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_on = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    is_completed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-assigned_on"]


class LessonPlan(models.Model):
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE)
    section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True, blank=True)
    teacher = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    chapter = models.CharField(max_length=200)
    topic = models.CharField(max_length=200)
    planned_date = models.DateField()
    completed = models.BooleanField(default=False)
    completion_pct = models.PositiveIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-planned_date"]
