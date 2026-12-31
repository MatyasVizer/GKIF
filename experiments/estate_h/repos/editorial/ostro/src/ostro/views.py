"""Cuts broadcasts into podcast episodes and sends them to the directories."""

from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["POST"])
def create(request):
    return Response(status=201)


@api_view(["GET"])
def read(request, episode_id):
    return Response(status=200)
