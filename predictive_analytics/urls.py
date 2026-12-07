from django.urls import path
from . import views

app_name = "predictive_analytics"
urlpatterns = [
    path("", views.home, name="home"),
    path("forecasts/", views.forecasts, name="forecasts"),
    path("forecasts/run/", views.run_forecast, name="run_forecast"),
    path("scenarios/", views.scenarios, name="scenarios"),
    path("scenarios/run/", views.run_scenario, name="run_scenario"),
    path("anomalies/", views.anomalies, name="anomalies"),
    path("benchmarks/", views.benchmarks, name="benchmarks"),
]
