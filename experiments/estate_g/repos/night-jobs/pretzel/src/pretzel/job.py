"""Goes round all ovens, reads their temperatures and compares them with the plan."""

import asyncio

from dynaconf import Dynaconf

settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")
TIME_LIMIT = settings["oven-round-timeout"]
MAX_RETRIES = settings["max-retries"]


async def work() -> None:
    """One turn of the job. The steps are in the other modules."""


async def main() -> None:
    while True:
        async with asyncio.timeout(TIME_LIMIT):
            await work()
        await asyncio.sleep(60)


if __name__ == "__main__":
    asyncio.run(main())
