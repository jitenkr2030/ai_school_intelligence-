"""LMS views — courses, lessons, quizzes, assignments."""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from users.decorators import module_required
from .models import Course, LearningModule, LessonResource, CourseEnrollment, Quiz, QuizQuestion, QuizAttempt, Assignment, AssignmentSubmission, AILearningAssistantLog


def _school(request):
    return getattr(request, "school", None)


@module_required("lms")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    courses = Course.objects.filter(school=school).order_by("-created_at")
    total_courses = courses.count()
    total_enrollments = sum(c.enrollments.count() for c in courses)
    total_quizzes = Quiz.objects.filter(course__school=school).count()
    total_assignments = Assignment.objects.filter(course__school=school).count()
    return render(request, "lms/home.html", {
        "courses": courses, "total_courses": total_courses,
        "total_enrollments": total_enrollments, "total_quizzes": total_quizzes,
        "total_assignments": total_assignments,
    })


@module_required("lms")
def course_detail(request, pk):
    school = _school(request)
    course = get_object_or_404(Course, pk=pk, school=school)
    modules = course.modules.all().prefetch_related("resources")
    quizzes = course.quizzes.all()
    assignments = course.assignments.all()
    is_enrolled = False
    if hasattr(request.user, "student_profile") and request.user.student_profile:
        is_enrolled = course.enrollments.filter(student=request.user.student_profile, is_active=True).exists()
    return render(request, "lms/course_detail.html", {
        "course": course, "modules": modules, "quizzes": quizzes, "assignments": assignments,
        "is_enrolled": is_enrolled,
    })


@module_required("lms")
def course_create(request):
    school = _school(request)
    if request.method == "POST":
        course = Course.objects.create(
            school=school,
            title=request.POST.get("title"),
            description=request.POST.get("description", ""),
            instructor_id=request.POST.get("instructor") or None,
            is_published=request.POST.get("is_published") == "on",
        )
        messages.success(request, f"Course '{course.title}' created.")
        return redirect("lms:course_detail", pk=course.pk)
    return render(request, "lms/course_form.html", {"users": school.users.filter(is_active=True)})


@module_required("lms")
def quiz_take(request, pk):
    """Take a quiz — student submits answers."""
    school = _school(request)
    quiz = get_object_or_404(Quiz, pk=pk, course__school=school, is_published=True)
    questions = quiz.questions.all()
    if request.method == "POST":
        # Score answers
        score = 0
        answers = {}
        for q in questions:
            chosen = request.POST.get(f"q_{q.id}")
            answers[str(q.id)] = chosen
            if chosen == q.correct_option:
                score += q.marks
        is_passed = score >= quiz.pass_marks
        # Need a student — use first linked student if any
        student = getattr(request.user, "student_profile", None)
        attempt = QuizAttempt.objects.create(
            quiz=quiz, student=student, answers=answers, score=score, is_passed=is_passed,
            submitted_at=timezone.now(),
        )
        messages.success(request, f"You scored {score}/{quiz.total_marks}. {'Passed' if is_passed else 'Failed'}")
        return redirect("lms:quiz_result", pk=attempt.pk)
    return render(request, "lms/quiz_take.html", {"quiz": quiz, "questions": questions})


@module_required("lms")
def quiz_result(request, pk):
    attempt = get_object_or_404(QuizAttempt, pk=pk)
    return render(request, "lms/quiz_result.html", {"attempt": attempt})


from django.utils import timezone
