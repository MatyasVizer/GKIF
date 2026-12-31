---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/handbook/operations/environments.md
  - repos/handbook/operations/releasing.md
  - repos/handbook/operations/capacity.md
  - repos/handbook/architecture/how-the-services-fit.md
  - repos/handbook/architecture/limits-at-the-edge.md
  - repos/handbook/design-notes/03-one-place-asks-for-prices.md
  - repos/handbook/design-notes/12-rosters-are-private.md
  - repos/handbook/people/squads.md
  - repos/api-contracts/README.md
  - repos/sailing-platform/timetable-api/README.md
  - repos/sailing-platform/berth-planner/README.md
  - repos/sailing-platform/position-listener/README.md
  - repos/sailing-platform/docs/on-call.md
  - repos/booking/reservation-api/README.md
  - repos/booking/fare-api/README.md
  - repos/booking/docs/on-call.md
  - repos/booking-site/README.md
  - repos/quay-systems/checkin-api/README.md
  - repos/quay-systems/lane-allocator/README.md
  - repos/shoreside/crew-roster/README.md
  - repos/shoreside/notice-sender/README.md
  - repos/shoreside/docs/on-call.md
---
# Frequently asked questions

## Access and environments

### How do I get into production?
Ask in the chat. Access lapses after 4 hours, and nobody has it permanently.

### My change was fast enough in staging. Is that enough?
No. Staging is slow and has longer time limits to match, so it tells you nothing about speed. Watch the [canary](releases.md) instead.

### Why can't I find position-listener or weighbridge-reader in staging?
They are only installed in production. Their releases skip staging and start with the canary.

### Is there real passenger data in staging?
No, the passengers are invented. The ships are real.

### How far back can I look up a ship's position?
90 days, in both environments. Older positions are deleted.

## Calling services

### Why am I getting 429?
You passed the requests per minute allowed for your client address. The proxy counts, not the program. See [limits and timeouts](limits-and-timeouts.md).

### And 413?
Your body is too large. The maximum runs from 1 MiB for `fare-api` and `notice-sender` to 8 MiB for `crew-roster`.

### How do I cancel a reservation? `DELETE` is not in the contract.
Send `POST /v4/reservations/{bookingRef}/cancellation`. See [reservation-api](services/reservation-api.md).

### Where is the contract for checkin-api or lane-allocator?
In `swagger.json` next to the code in `quay-systems`. Only the services ashore are in `api-contracts`.

### How do I call position-listener?
You don't; it has no interface. Port 10138 answers a health check only.

### Can the gate ask fare-api for the price?
No. The price is fixed when the reservation is made, and the gate reads it there. All forbidden calls are in [service dependencies](service-dependencies.md).

### Can the gate show who is on duty?
No. Rosters are private and anyone can walk into a cabin. It shows the ship's name.

### Does everything retry failed calls?
No. `crew-roster` never retries, because a planner can press the button again. `booking-site` retries once, immediately. The other callers retry 2 to 6 times with growing pauses.

## Behaviour that looks like a bug

### Two berth plans for the same day differ. Which is right?
Both. [berth-planner](services/berth-planner.md) starts from scratch each time.

### Why does a departure appear twice in April?
The winter and summer timetables overlap for a week. The summer one wins.

### Why are departures an hour off?
The clocks have just changed and the cache is stale. Reload the season file; the stored hours are right.

### A ship was full at noon and has places tonight. Why?
The islanders' quota is opened to everyone the evening before departure.

### A ship disappeared from the map. Should I call someone?
Not if it is between the two northern islands, where there is no reception. If the whole fleet is gone, see [position-listener](services/position-listener.md).

### Why is a motorcycle missing from the lane plan?
Motorcycles are not counted. Deck hands place them in the corners.

### Why was a passenger not told about a delay at night?
[notice-sender](services/notice-sender.md) sends nothing between midnight and six, unless the passenger's own ship leaves in that time. The booking may also lack contact details (`ERR_NOTICE_NO_CONTACT`).

### Messages are hours late. Should I resend them?
No. The telephone company is holding them back after a storm, and resending makes the queue longer. Put a line on the website and wait.

### Can I round the islander fares?
No. The council sets them.

## Running and releasing

### Can I release on a Friday?
Not from June to August.

### Do gates stop when the network does?
No. They work from a list printed every hour, and those let in are entered afterwards.

### An alarm names notice-sender. Is that Bosun, since it is in `shoreside`?
No, it is Promenade. Check [ownership](ownership-and-contacts.md), not the repository name.

### Why does the website have more replicas than the documents say?
In July some are added by hand. If it is after September, someone may have forgotten to remove them.
