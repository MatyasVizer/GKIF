from django.urls import path

from . import views

urlpatterns = [
    path("v2/episodes", views.create),
    path("v2/published-episodes/<episode_id>", views.read),
]
