# position-listener

Listens to the radio beacons of the ships and works out when each one will arrive.

## How do I call it?

You do not. It has no interface. On port 10138 there is only a health check.

## Whom does it call?

position-listener calls berth-planner and timetable-api.

After a failed call there are up to 4 retries, with a growing pause between them.

## What surprises newcomers?

Between the two northern islands there is no reception. Ships vanish there and come back, and nobody needs to be called.

## Who can help me?

The Wheelhouse squad looks after position-listener. The version in use is 0.31.2.
