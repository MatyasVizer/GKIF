# Haulage planner

`haulage-planner`, version 4.5.0, maintained by Rental Engineering

Plans which low-loader takes which machine to which building site, and in what order.

**Talking to it.** It listens on port 4730. JSON only, and no login inside the depot network.

    POST /v2/haulage-trips    # a new haulage trip
    GET /v2/haulage-trips/{tripId}    # a look at one haulage trip

**Its own calls.** haulage-planner calls hire-desk and yard-board. If an answer does not come, haulage-planner tries again, up to three times.

**Closed door.** haulage-planner must never be called by web-counter.

**Time.** The time limit of haulage-planner is 85 seconds in production and 130 seconds in staging. The setting is `trip_plan_timeout`, in the umbrella's `config/` folder.

**From experience.** Low bridges are entered by hand, by drivers who have met them. The plan is only as good as their memory.
