# Workshop queue

`workshop-queue`, version 1.9.11, maintained by Depot Engineering

Sorts the repairs by urgency and tells the fitters which machine is next.

**Talking to it.** It listens on port 4720. JSON only, and no login inside the depot network.

    POST /v1/repair-jobs    # a new repair job
    GET /v1/repair-jobs/{jobNo}/progress    # a look at one repair job

**Its own calls.** workshop-queue calls machine-register and yard-board. If an answer does not come, workshop-queue does not try again. Sent anew, the same repair was booked under a new number, and the fitters met at the machine.

**Time.** The time limit of workshop-queue is 30 seconds in production and 75 seconds in staging. The setting is `job_booking_timeout`, in the umbrella's `config/` folder.

**From experience.** Fitters add photographs of what is broken. That is why the requests are large and why they come in bursts at the end of a shift.
