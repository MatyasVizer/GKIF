# courier-booking

## Overview

Books the van that fetches cool boxes from the practices, with our own drivers or with a carrier. The carriers close their books in the early afternoon. What is booked later is fetched the next morning, and the box needs fresh ice.

## Interface

courier-booking listens on port 7726. New entries arrive with `POST /v3/pickup-requests`, and `GET /v3/pickups/{pickupId}` gives one back. An entry is called off with `DELETE /v3/pickups/{pickupId}`. The largest request body it takes is 2 MiB. The rate limit is 150 req/min.

## Integration

courier-booking depends on sample-registration. review-queue is not allowed to call courier-booking.

courier-booking makes no retries when an outgoing call fails. Carriers treat every request as a new order and would send a second van.

## Contacts

Site Logistics maintains courier-booking. Release 2026.9.4 is live.
