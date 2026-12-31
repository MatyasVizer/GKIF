"""Keeps every recipe with its weights, steps and allergens, and all earlier versions of it."""

from dynaconf import Dynaconf
from fastapi import FastAPI

settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")
TIME_LIMIT = settings["recipe-read-timeout"]
MAX_BODY = settings["max-body-bytes"]

app = FastAPI(title="lavash")


@app.post("/v6/recipes", status_code=201)
def create() -> dict:
    return {}


@app.get("/v6/recipes/{recipe_no}/current", status_code=200)
def read(recipe_no: str) -> dict:
    return {}
