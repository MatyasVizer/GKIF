"""Settings of sirocco that are the same everywhere."""

INSTALLED_APPS = ["sirocco", "rest_framework"]
USE_TZ = True
ROOT_URLCONF = "sirocco.urls"
MAX_RETRIES = 2

PROGRAMS = {
    "tramontana": "http://tramontana.calderwick.lan:22220",
}
