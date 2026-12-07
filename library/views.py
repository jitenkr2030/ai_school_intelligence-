"""Library views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db.models import Count
from django.contrib import messages
from users.decorators import module_required
from students.models import Student
from .models import Book, BookIssue, Reservation


def _school(request):
    return getattr(request, "school", None)


@module_required("students")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    books = Book.objects.filter(school=school)
    total_books = books.count()
    total_copies = sum(b.total_copies for b in books)
    available_copies = sum(b.available_copies for b in books)
    issued_count = BookIssue.objects.filter(book__school=school, status="issued").count()
    overdue_count = BookIssue.objects.filter(book__school=school, status="overdue").count()
    today = timezone.localdate()
    # Most-issued books
    popular = books.annotate(issue_count=Count("issues")).order_by("-issue_count")[:10]
    pending_returns = BookIssue.objects.filter(book__school=school, status__in=["issued", "overdue"]).select_related("book", "issued_to_student").order_by("due_date")[:15]
    return render(request, "library/home.html", {
        "total_books": total_books, "total_copies": total_copies,
        "available_copies": available_copies, "issued_count": issued_count,
        "overdue_count": overdue_count, "popular": popular, "pending_returns": pending_returns,
        "books_sample": books[:10], "today": today,
    })


@module_required("students")
def book_list(request):
    school = _school(request)
    books = Book.objects.filter(school=school).order_by("title")
    q = request.GET.get("q")
    if q:
        from django.db.models import Q
        books = books.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q))
    return render(request, "library/book_list.html", {"books": books, "q": q or ""})


@module_required("students")
def book_issue(request):
    school = _school(request)
    if request.method == "POST":
        book = Book.objects.filter(pk=request.POST.get("book"), school=school).first()
        student = Student.objects.filter(pk=request.POST.get("student"), school=school).first()
        if book and student and book.available_copies > 0:
            import datetime
            issue = BookIssue.objects.create(
                book=book, issued_to_student=student,
                issue_date=datetime.date.today(),
                due_date=datetime.date.today() + datetime.timedelta(days=14),
                issued_by=request.user,
            )
            book.available_copies -= 1
            if book.available_copies == 0:
                book.is_active = True
            book.save()
            messages.success(request, f"Book '{book.title}' issued to {student.full_name}.")
        else:
            messages.error(request, "Book or student not found, or book not available.")
    return redirect("library:home")
