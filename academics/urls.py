from django.urls import path
from . import views

app_name = "academics"

urlpatterns = [
    path("", views.home, name="home"),
    path("exams/", views.exam_list, name="exam_list"),
    path("exams/new/", views.exam_create, name="exam_create"),
    path("exams/<int:pk>/", views.exam_detail, name="exam_detail"),
    path("exams/<int:exam_id>/marks/<int:subject_id>/", views.mark_entry, name="mark_entry"),
    path("timetable/", views.timetable, name="timetable"),
    path("homework/", views.homework_list, name="homework"),
]
