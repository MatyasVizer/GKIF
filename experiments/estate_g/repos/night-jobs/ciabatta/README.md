# ciabatta

Guesses every afternoon how much the shops will order in the coming fortnight.

This is a job and not an API. It starts with the container, does its turn, pauses and starts over. The platform checks on port 17320 whether ciabatta is alive.

**Who:** the Tamar squad looks after ciabatta.

**What is running:** release 1.22.7 of ciabatta.

**What it needs:** The job ciabatta calls bannock and farinata.

**How long a turn may last:** In production ciabatta gives up after 420 seconds. It does not run anywhere else. You can change this with `forecast-run-timeout` in `settings.toml`.

**What to know:** It knows school holidays and football. It does not know the weather, and hot weekends surprise it each time.
