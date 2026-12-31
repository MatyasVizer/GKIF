# weighbridge-reader

Reads the scales that lorries drive over and passes the weight on.

- Squad: quayside
- Version: 0.9.8
- Port: 15440
- Setting for the time limit: `SCALE_READ_TIMEOUT_SECONDS`

## Connections

weighbridge-reader calls lane-allocator.

After a failed call there are up to 6 retries, with a growing pause between them.

## From the cabin

A lorry that brakes on the scale weighs too much for a moment. Only a weight that holds still is passed on.
