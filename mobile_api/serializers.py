"""Serializers for the mobile API."""
from rest_framework import serializers
from students.models import Student
from attendance.models import Attendance
from fees.models import FeeInvoice, FeePayment
from academics.models import Mark, Homework, Timetable
from transport.models import StudentRouteAllocation
from safety.models import Incident
from users.models import User


class UserSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source="school.name", read_only=True)
    role_display = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "role", "role_display", "phone", "school_name"]


class StudentSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    class_name = serializers.CharField(source="class_obj.name", read_only=True)
    section_name = serializers.CharField(source="section.name", read_only=True)
    school_name = serializers.CharField(source="school.name", read_only=True)

    class Meta:
        model = Student
        fields = ["id", "admission_number", "full_name", "first_name", "last_name",
                  "class_name", "section_name", "roll_number", "school_name",
                  "status", "photo"]


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ["id", "date", "status", "source", "notes"]


class MarkSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    exam_name = serializers.CharField(source="exam.name", read_only=True)

    class Meta:
        model = Mark
        fields = ["id", "exam_name", "subject_name", "marks_obtained", "grade"]


class FeeInvoiceSerializer(serializers.ModelSerializer):
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    paid_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    balance = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = FeeInvoice
        fields = ["id", "invoice_number", "issue_date", "due_date",
                  "total_amount", "paid_amount", "balance", "status"]


class HomeworkSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    class_name = serializers.CharField(source="class_obj.name", read_only=True)

    class Meta:
        model = Homework
        fields = ["id", "title", "description", "subject_name", "class_name",
                  "assigned_on", "due_date", "is_completed"]


class TransportAllocationSerializer(serializers.ModelSerializer):
    route_name = serializers.CharField(source="route.name", read_only=True)
    bus_number = serializers.CharField(source="route.bus.registration_number", read_only=True)
    pickup_stop = serializers.CharField(source="pickup_stop.name", read_only=True, default="")

    class Meta:
        model = StudentRouteAllocation
        fields = ["id", "route_name", "bus_number", "pickup_stop", "fee_amount", "is_active"]


class IncidentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incident
        fields = ["id", "category", "severity", "location", "incident_date", "status", "description"]
