"""Settings of ostro that are the same everywhere."""

INSTALLED_APPS = ["ostro", "rest_framework"]
USE_TZ = True
ROOT_URLCONF = "ostro.urls"
MAX_RETRIES = 3

PROGRAMS = {
    "bora": "http://bora.calderwick.lan:21120",
    "sirocco": "http://sirocco.calderwick.lan:22210",
}
