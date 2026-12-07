from django.urls import path
from . import views

app_name = "surveys"
urlpatterns = [
    path("", views.home, name="home"),
    path("<int:pk>/", views.survey_detail, name="detail"),
    path("<int:pk>/take/", views.survey_take, name="take"),
    path("complaints/", views.complaints, name="complaints"),
]
