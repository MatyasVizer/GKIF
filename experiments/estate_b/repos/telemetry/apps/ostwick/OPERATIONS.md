# Operating ostwick

## Settings that matter

A request may take 2s in production. In staging it may take 6s. The setting is `ARCHIVE_QUERY_DEADLINE` in the ConfigMap.

Production has 4 copies with a memory limit of 6144Mi each.

## OST-E09

Printed when the time is up. The message says what was being done at that moment. Find out what was slow before you change the setting.

## OST-E12

The data was wrong, not the program. Leave the pods alone.

## If something is wrong

Slow answers for a single meter usually come from a caller that asks for ten years when it needs one. The access log shows the period asked for.
