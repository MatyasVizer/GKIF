from django.urls import path

from . import views

urlpatterns = [
    path("v3/recordings", views.create),
    path("v3/recordings/<recording_id>", views.read),
]
