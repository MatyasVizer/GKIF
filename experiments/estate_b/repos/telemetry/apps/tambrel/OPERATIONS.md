# Operating tambrel

## Settings that matter

A request may take 40s in production. In staging it may take 90s. The setting is `INTAKE_REQUEST_DEADLINE` in the ConfigMap.

tambrel does not try again. A collector keeps its readings until they are accepted, so it will come back by itself.

Production has 9 copies with a memory limit of 640Mi each.

## TAM-E17

Printed when the time is up. The message says what was being done at that moment. Find out what was slow before you change the setting.

## TAM-E31

The data was wrong, not the program. Leave the pods alone.

## If something is wrong

Signature failures from one street point to a collector whose clock is off. The same failures from everywhere point to our certificate.
