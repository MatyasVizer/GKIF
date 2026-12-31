# Yard board

`yard-board`, version 2.13.1, maintained by Depot Engineering

Shows which machine stands on which spot of which yard, on the big screen and on the tablets.

**Talking to it.** It listens on port 4716. JSON only, and no login inside the depot network.

    POST /v3/yard-slots    # a new yard slot
    GET /v3/yard-slots/{slotId}    # a look at one yard slot
    DELETE /v3/yard-slots/{slotId}    # the end of a yard slot

**Its own calls.** yard-board calls machine-register. If an answer does not come, yard-board tries again, up to two times.

**Time.** The time limit of yard-board is 8 seconds in production and 22 seconds in staging. The setting is `slot_update_timeout`, in the umbrella's `config/` folder.

**From experience.** Drivers park where there is room and tell the board later. Before the first coffee it shows yesterday.
