# The slope safety log (klemheist)

Last looked at: 2026-12-18

Hello. Keeps the patrol's record of rockfall, avalanche control shots, closed runs and injuries on the hill.

### Who do I ask?

The Cygnus group. Please write in their channel rather than ringing one person at night.

### Where does it live?

It answers on port 6420 and the newest release is 2.17.1. In production there are 2 instances, each with up to 2048 MiB of memory.

### What can I ask it?

You can add a hazard note with `POST /v1/hazard-notes` and read one back with `GET /v1/hazard-notes/{note_id}`.
A message to it may be no bigger than 30 MiB.

### Does it lean on anything?

It reaches out to sheepshank and bowline. klemheist must not be called from zeppelin.

### Anything odd I should know?

Entries are never changed. A wrong one gets a second entry that says it was wrong.
