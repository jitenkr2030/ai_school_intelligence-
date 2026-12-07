"""AI Principal Assistant views."""
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from users.decorators import module_required
from .models import AIQuery
from .engine import answer, HINTS


def _school(request):
    return getattr(request, "school", None)


@module_required("ai_assistant")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    response = None
    query_text = ""
    if request.method == "POST":
        query_text = request.POST.get("question", "").strip()
        if query_text:
            result = answer(query_text, school, request.user)
            response = result
            AIQuery.objects.create(
                user=request.user, school=school, question=query_text,
                intent=result["intent"], response=result["text"],
                sources=result["sources"], reporting_period=result["period"],
                is_estimate=result["is_estimate"], calculation=result["calculation"],
            )
    recent = AIQuery.objects.filter(school=school).order_by("-created_at")[:10]
    return render(request, "ai_assistant/home.html", {
        "response": response, "query": query_text, "recent": recent, "hints": HINTS,
    })
