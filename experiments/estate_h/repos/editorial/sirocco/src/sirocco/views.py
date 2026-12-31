"""Holds what goes out when, on all five of our stations, from the breakfast show to the shipping forecast."""

from rest_framework.decorators import api_view
from rest_framework.response import Response


@api_view(["POST"])
def create(request):
    return Response(status=201)


@api_view(["GET"])
def read(request, programme_id):
    return Response(status=200)
