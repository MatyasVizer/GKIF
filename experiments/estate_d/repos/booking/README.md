# Booking

Two Kotlin programs that sell a place on a ship. They are kept together because a reservation without a price is worth nothing.

| | reservation-api | fare-api |
|---|---|---|
| Squad | purser | purser |
| Port | 10240 | 10255 |
| Version | 8.2.1 | 5.1.3 |
| Requests per minute | 1900 | 5400 |
| Largest body | 3 MiB | 1 MiB |
| Memory | 2304 MiB | 576 MiB |

Build both with `./gradlew build`. The numbers for the clusters are in `deploy/` below each program, and the contracts are in the repository `api-contracts`.
