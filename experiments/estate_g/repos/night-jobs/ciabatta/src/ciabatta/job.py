"""Guesses every afternoon how much the shops will order in the coming fortnight."""

import asyncio

from dynaconf import Dynaconf

settings = Dynaconf(settings_files=["settings.toml"], environments=True, env_switcher="STAGE")
TIME_LIMIT = settings["forecast-run-timeout"]


async def work() -> None:
    """One turn of the job. The steps are in the other modules."""


async def main() -> None:
    while True:
        async with asyncio.timeout(TIME_LIMIT):
            await work()
        await asyncio.sleep(24 * 3600)


if __name__ == "__main__":
    asyncio.run(main())
