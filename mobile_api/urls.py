from django.urls import path
from . import views

app_name = "mobile_api"

urlpatterns = [
    path("login/", views.MobileLoginView.as_view(), name="login"),
    path("logout/", views.MobileLogoutView.as_view(), name="logout"),
    path("me/", views.MeView.as_view(), name="me"),
    path("parent/children/", views.ParentChildrenView.as_view(), name="parent_children"),
    path("student/self/", views.StudentSelfView.as_view(), name="student_self"),
    path("student/<int:student_id>/attendance/", views.StudentAttendanceView.as_view(), name="student_attendance"),
    path("student/<int:student_id>/marks/", views.StudentMarksView.as_view(), name="student_marks"),
    path("student/<int:student_id>/fees/", views.StudentFeesView.as_view(), name="student_fees"),
    path("student/<int:student_id>/homework/", views.StudentHomeworkView.as_view(), name="student_homework"),
    path("student/<int:student_id>/transport/", views.StudentTransportView.as_view(), name="student_transport"),
    path("teacher/classes/", views.TeacherClassesView.as_view(), name="teacher_classes"),
    path("teacher/today/", views.TeacherTodayClassesView.as_view(), name="teacher_today"),
    path("incidents/open/", views.OpenIncidentsView.as_view(), name="open_incidents"),
]
