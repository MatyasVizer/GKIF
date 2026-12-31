# Operations

## Time limits

`LETTER_RENDER_DEADLINE` decides how long fenwright works on one request: 35 sec in production and 120 sec in staging. Beyond that it logs FEN-E33 and stops.

## Failed calls

fenwright does not try again. The printing company charges for every file it receives, including the same one twice.

## Size

2 copies run in production. The memory limit is 2304Mi per copy, and it has been reached twice, both times because of a leak and not because of traffic.

## Known trouble

Letters with empty fields come from a caller that sends the old field names. The template's change list tells you since when the names have been different.

FEN-E36 is a correct refusal.
