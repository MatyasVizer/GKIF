# The snow gun controller (prusik)

Last looked at: 2026-12-18

Hello. Opens and closes the snow guns and lances according to wet-bulb temperature and the water in the pond.

### Who do I ask?

The Auriga group. Please write in their channel rather than ringing one person at night.

### Where does it live?

It answers on port 6410 and the newest release is 7.3.5. In production there are 2 instances, each with up to 1152 MiB of memory.

### What can I ask it?

You can add a gun run with `POST /v3/snow-runs` and read one back with `GET /v3/gun-runs/{run_id}`.
A message to it may be no bigger than 9 MiB. The edge admits 360 requests per minute for each key.

### Does it lean on anything?

It reaches out to sheepshank. prusik must not be called from munter.

### Anything odd I should know?

A gun that has stood all summer often needs two starts. The crews call it waking up.
