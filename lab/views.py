"""Lab views."""
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Count
from users.decorators import module_required
from .models import Laboratory, LabEquipment, Chemical, LabExperiment, LabIncident


def _school(request):
    return getattr(request, "school", None)


@module_required("dashboard")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    labs = Laboratory.objects.filter(school=school)
    equipment = LabEquipment.objects.filter(lab__school=school)
    chemicals = Chemical.objects.filter(lab__school=school)
    experiments = LabExperiment.objects.filter(lab__school=school)
    incidents = LabIncident.objects.filter(lab__school=school)
    return render(request, "lab/home.html", {
        "labs": labs, "equipment_count": equipment.count(),
        "chemical_count": chemicals.count(),
        "experiments_count": experiments.count(),
        "incidents_count": incidents.count(),
        "recent_equipment": equipment[:8], "recent_experiments": experiments.order_by("-scheduled_date")[:8],
        "open_incidents": incidents.filter(resolved=False)[:5],
    })


@module_required("dashboard")
def lab_detail(request, pk):
    school = _school(request)
    lab = get_object_or_404(Laboratory, pk=pk, school=school)
    equipment = lab.equipment.all()
    chemicals = lab.chemicals.all()
    experiments = lab.experiments.all()
    return render(request, "lab/detail.html", {
        "lab": lab, "equipment": equipment, "chemicals": chemicals, "experiments": experiments,
    })
