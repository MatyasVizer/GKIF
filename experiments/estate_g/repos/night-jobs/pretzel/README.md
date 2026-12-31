# pretzel

Goes round all ovens, reads their temperatures and compares them with the plan.

This is a job and not an API. It starts with the container, does its turn, pauses and starts over. The platform checks on port 17310 whether pretzel is alive.

**Who:** the Wye squad looks after pretzel.

**What is running:** release 0.33.5 of pretzel.

**What it needs:** The job pretzel calls focaccia. If a call fails, pretzel makes 5 retries before it reports an error.

**How long a turn may last:** In production pretzel gives up after 130 seconds, in staging after 210 seconds. You can change this with `oven-round-timeout` in `settings.toml`.

**What to know:** The oldest oven reports in Fahrenheit. The job knows this, the display on the oven door does not say so.
