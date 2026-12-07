"""Website builder views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from users.decorators import module_required
from .models import WebsitePage, NewsArticle, Event, EventRegistration, PhotoGallery, VideoGallery, WebsiteEnquiry, CampaignTracking


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    pages = WebsitePage.objects.filter(school=school)
    news = NewsArticle.objects.filter(school=school).order_by("-published_at")[:10]
    events = Event.objects.filter(school=school).order_by("-start_date")[:10]
    enquiries = WebsiteEnquiry.objects.filter(school=school).order_by("-submitted_at")[:20]
    campaigns = CampaignTracking.objects.filter(school=school)
    photos = PhotoGallery.objects.filter(school=school)[:12]
    videos = VideoGallery.objects.filter(school=school)[:6]
    return render(request, "website/home.html", {
        "pages": pages, "news": news, "events": events, "enquiries": enquiries,
        "campaigns": campaigns, "photos": photos, "videos": videos,
    })


@module_required("dashboard")
def page_create(request):
    school = _school(request)
    if request.method == "POST":
        from django.utils.text import slugify
        page = WebsitePage.objects.create(
            school=school,
            page_type=request.POST.get("page_type", "other"),
            slug=slugify(request.POST.get("slug") or request.POST.get("title")),
            title=request.POST.get("title"),
            body_html=request.POST.get("body_html", ""),
            seo_title=request.POST.get("seo_title", ""),
            seo_description=request.POST.get("seo_description", ""),
            seo_keywords=request.POST.get("seo_keywords", ""),
            is_published=request.POST.get("is_published") == "on",
        )
        messages.success(request, f"Page '{page.title}' created.")
        return redirect("website:home")
    return render(request, "website/page_form.html", {"page_types": WebsitePage.PageType.choices})


@module_required("dashboard")
def public_view(request, slug):
    """Public-facing page (no auth) — render the school's website page."""
    school = _school(request)
    page = get_object_or_404(WebsitePage, school=school, slug=slug, is_published=True)
    return render(request, "website/public.html", {"page": page, "school": school})
