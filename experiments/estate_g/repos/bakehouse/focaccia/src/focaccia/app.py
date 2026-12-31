"""Decides which dough goes into which oven at what hour of the night."""

from dynaconf import Dynaconf
from fastapi import FastAPI

settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")
TIME_LIMIT = settings["bake-plan-timeout"]
MAX_BODY = settings["max-body-bytes"]

app = FastAPI(title="focaccia")


@app.post("/v3/bake-plans", status_code=201)
def create() -> dict:
    return {}


@app.get("/v3/bake-plans/{plan_no}", status_code=200)
def read(plan_no: str) -> dict:
    return {}
