from django.urls import path

from . import views

urlpatterns = [
    path("v5/programmes", views.create),
    path("v5/programmes/<programme_id>", views.read),
]
