"""Mobile API views — endpoints used by Parent / Student / Teacher mobile apps.

Sections 25 & 26 of blueprint.

Authentication: session auth (the mobile app logs in via /api-mobile/login/)
"""
from django.utils import timezone
from rest_framework import viewsets, views
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication

from students.models import Student, Guardian
from attendance.models import Attendance
from fees.models import FeeInvoice, FeePayment
from academics.models import Mark, Homework, Timetable, Period
from transport.models import StudentRouteAllocation
from safety.models import Incident
from users.models import User

from .serializers import (
    UserSerializer, StudentSerializer, AttendanceSerializer, MarkSerializer,
    FeeInvoiceSerializer, HomeworkSerializer, TransportAllocationSerializer,
    IncidentSerializer,
)


class MobileLoginView(views.APIView):
    """Mobile app login — accepts email+password, returns user + role."""
    def post(self, request):
        from django.contrib.auth import authenticate
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")
        user = authenticate(request, username=email, password=password)
        if user is None:
            from users.models import User
            try:
                u = User.objects.get(email__iexact=email)
                if u.check_password(password):
                    user = u
            except User.DoesNotExist:
                user = None
        if user is None or not user.is_active:
            return Response({"error": "Invalid credentials"}, status=401)
        # Log them in for session auth
        from django.contrib.auth import login
        login(request, user)
        return Response({
            "user": UserSerializer(user).data,
            "school_id": user.school_id,
            "school_name": user.school.name if user.school else None,
        })


class MobileLogoutView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        from django.contrib.auth import logout
        logout(request)
        return Response({"ok": True})


class MeView(views.APIView):
    """Get the current user's profile."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ParentChildrenView(views.APIView):
    """Parent app — list of children linked to this parent account."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        user = request.user
        guardians = Guardian.objects.filter(linked_user=user)
        children = Student.objects.filter(guardians__in=guardians, status="active").distinct()
        if not children.exists():
            children = Student.objects.filter(linked_user=user, status="active")
        return Response(StudentSerializer(children, many=True).data)


class StudentSelfView(views.APIView):
    """Student app — own profile."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        student = Student.objects.filter(linked_user=request.user).first()
        if not student:
            return Response({"error": "No student profile linked"}, status=404)
        return Response(StudentSerializer(student).data)


class StudentAttendanceView(views.APIView):
    """Attendance for a student (parent / student app)."""
    permission_classes = [IsAuthenticated]
    def get(self, request, student_id):
        records = Attendance.objects.filter(student_id=student_id).order_by("-date")[:60]
        return Response(AttendanceSerializer(records, many=True).data)


class StudentMarksView(views.APIView):
    """Marks for a student."""
    permission_classes = [IsAuthenticated]
    def get(self, request, student_id):
        marks = Mark.objects.filter(student_id=student_id).order_by("-entered_at")[:50]
        return Response(MarkSerializer(marks, many=True).data)


class StudentFeesView(views.APIView):
    """Fee invoices for a student."""
    permission_classes = [IsAuthenticated]
    def get(self, request, student_id):
        invoices = FeeInvoice.objects.filter(student_id=student_id).order_by("-issue_date")
        return Response(FeeInvoiceSerializer(invoices, many=True).data)


class StudentHomeworkView(views.APIView):
    """Homework for a student's class."""
    permission_classes = [IsAuthenticated]
    def get(self, request, student_id):
        student = Student.objects.filter(pk=student_id).first()
        if not student:
            return Response([])
        hw = Homework.objects.filter(class_obj=student.class_obj, section=student.section).order_by("-due_date")[:20]
        return Response(HomeworkSerializer(hw, many=True).data)


class StudentTransportView(views.APIView):
    """Transport allocations for a student."""
    permission_classes = [IsAuthenticated]
    def get(self, request, student_id):
        allocations = StudentRouteAllocation.objects.filter(student_id=student_id, is_active=True)
        return Response(TransportAllocationSerializer(allocations, many=True).data)


class TeacherClassesView(views.APIView):
    """Teacher app — list of teaching assignments + homeroom sections."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        from academics.models import SubjectTeacher
        from students.models import Section
        teaching = SubjectTeacher.objects.filter(teacher=request.user, is_active=True).select_related("subject", "class_obj", "section")
        homerooms = Section.objects.filter(class_teacher=request.user)
        return Response({
            "teaching": [
                {
                    "subject": t.subject.name,
                    "class": t.class_obj.name,
                    "section": t.section.name if t.section else "",
                    "students_count": t.section.students.filter(status="active").count() if t.section else 0,
                }
                for t in teaching
            ],
            "homerooms": [
                {"class": s.class_obj.name, "section": s.name} for s in homerooms
            ],
        })


class TeacherTodayClassesView(views.APIView):
    """Teacher app — today's classes from the timetable."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        today_code = timezone.localdate().strftime("%a").lower()[:3]
        periods = Period.objects.filter(school=request.user.school).order_by("order")
        slots = []
        for p in periods:
            tt = Timetable.objects.filter(teacher=request.user, day_of_week=today_code, period=p).first()
            if tt:
                slots.append({
                    "period": p.name,
                    "start_time": p.start_time.isoformat(),
                    "end_time": p.end_time.isoformat(),
                    "subject": tt.subject.name if tt.subject else "",
                    "class": tt.class_obj.name,
                    "section": tt.section.name if tt.section else "",
                    "room": tt.room,
                })
        return Response({"today": today_code, "slots": slots})


class OpenIncidentsView(views.APIView):
    """For parent app — open incidents affecting their children."""
    permission_classes = [IsAuthenticated]
    def get(self, request):
        incidents = Incident.objects.filter(school=request.user.school, status__in=["open","investigating","action_pending"]).order_by("-incident_date")[:10]
        return Response(IncidentSerializer(incidents, many=True).data)
