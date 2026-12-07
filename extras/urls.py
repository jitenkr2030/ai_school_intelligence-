from django.urls import path
from . import views

app_name = "extras"

urlpatterns = [
    path("", views.home, name="home"),
    path("sports/", views.sports, name="sports"),
    path("houses/", views.houses, name="houses"),
    path("scholarships/", views.scholarships, name="scholarships"),
    path("alumni/", views.alumni, name="alumni"),
    path("career/", views.career, name="career"),
    path("special-ed/", views.special_ed, name="special_ed"),
    path("clinic/", views.clinic, name="clinic"),
    path("visitors/", views.visitors, name="visitors"),
    path("parking/", views.parking, name="parking"),
    path("energy/", views.energy, name="energy"),
    path("solar/", views.solar, name="solar"),
    path("waste/", views.waste, name="waste"),
    path("store/", views.store, name="store"),
    path("uniforms/", views.uniforms, name="uniforms"),
    path("certificates/", views.certificates, name="certificates"),
    path("donations/", views.donations, name="donations"),
    path("rankings/", views.rankings, name="rankings"),
]
