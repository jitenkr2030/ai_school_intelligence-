from django.urls import path
from . import views

app_name = "rag_ai"
urlpatterns = [
    path("", views.home, name="home"),
    path("kb/add/", views.kb_add, name="kb_add"),
    path("query/", views.rag_query, name="query"),
]
