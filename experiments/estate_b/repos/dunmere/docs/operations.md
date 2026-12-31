# Operations

## Time limits

`PORTAL_UPSTREAM_DEADLINE` decides how long dunmere works on one request: 6 sec in production and 28 sec in staging. Beyond that it logs DUN-E05 and stops.

## Failed calls

When a call fails, dunmere tries again, up to two times, before it reports an error.

## Size

7 copies run in production. The memory limit is 576Mi per copy, and it has been reached twice, both times because of a leak and not because of traffic.

## Known trouble

When members report an empty page, try the same page with a test member. If that works, the member's household is missing a meter, which is a matter for the office.

DUN-E11 is a correct refusal.
