"""Edge AI views."""
from django.shortcuts import render
from users.decorators import module_required
from .models import EdgeDevice, AIModel, EdgeModelDeployment, CameraModelConfig, ModelHumanFeedback, ModelPerformanceReport, OfflineEventBuffer


def _school(request):
    return getattr(request, "school", None)


@module_required("safety")
def home(request):
    school = _school(request)
    if not school:
        return render(request, "dashboard/no_school.html")
    devices = EdgeDevice.objects.filter(school=school)
    models = AIModel.objects.all()
    deployments = EdgeModelDeployment.objects.filter(edge_device__school=school)
    pending_buffer = OfflineEventBuffer.objects.filter(edge_device__school=school, is_synced=False).count()
    return render(request, "edge_ai/home.html", {
        "devices": devices, "models": models,
        "deployments": deployments, "pending_buffer": pending_buffer,
        "configs": CameraModelConfig.objects.filter(camera__school=school)[:50],
    })


@module_required("safety")
def device_detail(request, pk):
    from django.shortcuts import get_object_or_404
    school = _school(request)
    device = get_object_or_404(EdgeDevice, pk=pk, school=school)
    deployments = device.deployments.all()
    buffer = device.offline_buffer.all()[:100]
    return render(request, "edge_ai/device_detail.html", {"device": device, "deployments": deployments, "buffer": buffer})
