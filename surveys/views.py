"""Surveys views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from users.decorators import module_required
from .models import Survey, SurveyQuestion, SurveyResponse, SurveyAnswer, FeedbackTopic, Complaint


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    surveys = Survey.objects.filter(school=school).order_by("-created_at")
    total_responses = SurveyResponse.objects.filter(survey__school=school).count()
    open_complaints = Complaint.objects.filter(school=school, status__in=["open","in_progress"]).count()
    topics = FeedbackTopic.objects.all()[:10]
    return render(request, "surveys/home.html", {
        "surveys": surveys, "total_responses": total_responses,
        "open_complaints": open_complaints, "topics": topics,
    })


@module_required("dashboard")
def survey_detail(request, pk):
    school = _school(request)
    survey = get_object_or_404(Survey, pk=pk, school=school)
    questions = survey.questions.all()
    responses = survey.responses.all()
    return render(request, "surveys/detail.html", {
        "survey": survey, "questions": questions, "responses": responses,
    })


@module_required("dashboard")
def survey_take(request, pk):
    """Submit a response to a survey."""
    school = _school(request)
    survey = get_object_or_404(Survey, pk=pk, school=school)
    if request.method == "POST":
        is_anon = request.POST.get("anonymous") == "on" or survey.is_anonymous
        response = SurveyResponse.objects.create(
            survey=survey, respondent=None if is_anon else request.user,
            respondent_label="Anonymous" if is_anon else request.user.email,
            is_anonymous=is_anon,
        )
        for q in survey.questions.all():
            val = request.POST.get(f"q_{q.id}")
            if not val:
                continue
            if q.question_type == "rating":
                SurveyAnswer.objects.create(response=response, question=q, rating_value=int(val))
            elif q.question_type == "yesno":
                SurveyAnswer.objects.create(response=response, question=q, bool_value=(val=="yes"))
            elif q.question_type == "mcq":
                SurveyAnswer.objects.create(response=response, question=q, choice_value=val)
            else:
                SurveyAnswer.objects.create(response=response, question=q, text_value=val)
        messages.success(request, "Response submitted.")
        return redirect("surveys:home")
    return render(request, "surveys/take.html", {"survey": survey})


@module_required("dashboard")
def complaints(request):
    school = _school(request)
    items = Complaint.objects.filter(school=school).order_by("-created_at")
    return render(request, "surveys/complaints.html", {"complaints": items})
