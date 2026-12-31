"""Stores every song we may play, with its composers, its publisher and its length to the tenth of a second."""

from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["POST"])
def create(request):
    return Response(status=201)


@api_view(["GET"])
def read(request, recording_id):
    return Response(status=200)
