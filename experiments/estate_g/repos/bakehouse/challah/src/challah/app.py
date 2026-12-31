"""Prints the label on each bag, with ingredients, allergens and the best-before day."""

from dynaconf import Dynaconf
from fastapi import FastAPI

settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")
TIME_LIMIT = settings["label-print-timeout"]
MAX_BODY = settings["max-body-bytes"]
MAX_RETRIES = settings["max-retries"]

app = FastAPI(title="challah")


@app.post("/v2/labels", status_code=201)
def create() -> dict:
    return {}


@app.get("/v2/labels/{label_no}", status_code=200)
def read(label_no: str) -> dict:
    return {}
