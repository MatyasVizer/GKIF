"""Counts flour, butter, seeds and everything else on the shelves, and says when to buy more."""

from dynaconf import Dynaconf
from fastapi import FastAPI

settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")
TIME_LIMIT = settings["shelf-count-timeout"]
MAX_BODY = settings["max-body-bytes"]
MAX_RETRIES = settings["max-retries"]

app = FastAPI(title="stollen")


@app.post("/v1/goods-in", status_code=201)
def create() -> dict:
    return {}


@app.get("/v1/goods-in/{delivery_no}", status_code=200)
def read(delivery_no: str) -> dict:
    return {}
