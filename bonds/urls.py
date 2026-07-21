from django.urls import path
from . import views

app_name = "bonds"
urlpatterns = [
    path("", views.catalogue, name="catalogue"),
    path("bonds/<int:pk>/", views.detail, name="detail"),
    path("compare/", views.compare, name="compare"),
    path("learn/", views.knowledge, name="knowledge"),
]
