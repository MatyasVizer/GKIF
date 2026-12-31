# Operating skerrow

## Settings that matter

One step may take 70s in production. We do not run skerrow in staging; there are no readings there worth checking. The setting is `CHECK_STEP_DEADLINE` in the ConfigMap.

When a call fails, skerrow tries again, up to six times, before it reports an error.

Production has 3 copies with a memory limit of 1792Mi each.

## SKR-E21

Printed when the time is up. The message says what was being done at that moment. Find out what was slow before you change the setting.

## SKR-E38

The data was wrong, not the program. Leave the pods alone.

## If something is wrong

If no alarms have come in for a day, look at the bookmark on the status page. A bookmark that does not move means that one entry cannot be read. Skip that entry and write down its number.
