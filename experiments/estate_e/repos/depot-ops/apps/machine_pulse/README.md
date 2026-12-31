# Machine pulse

`machine-pulse`, version 0.43.0, maintained by Fleet Engineering

Collects engine hours, fuel and fault codes from the boxes in the machines and orders a repair when one is due.

**Talking to it.** Nobody talks to machine-pulse. Port 4740 is open for the health check of Nomad and for nothing else.

**Its own calls.** machine-pulse calls machine-register and workshop-queue. If an answer does not come, machine-pulse tries again, up to five times.

**Time.** The time limit of machine-pulse is 140 seconds in production, and it does not run anywhere else. The setting is `pulse_batch_timeout`, in the umbrella's `config/` folder.

**From experience.** Boxes in tunnels and basements send nothing for weeks and then everything at once.
