# On call for quay-systems

Read the part of the program that is named in the alarm. Ring the squad if you are stuck; the squads are in the handbook.

## checkin-api

Healthy in production means 3 instances of checkin-api, each below 352 MiB of memory.

checkin-api may take 6 seconds in production and 11 seconds in staging before the work is dropped. The log then says `ERR_GATE_SCAN_TIMEOUT`. The limit is `GATE_SCAN_TIMEOUT_SECONDS` in `quay-systems/ansible/group_vars/prod/checkin-api.yml`.

Look at the services behind checkin-api before you look at checkin-api. If one gate refuses everybody, clean its reader and then swap it with the spare in the cabin. If all gates do, hand out the printed lists before you look for the reason.

`ERR_GATE_TICKET_USED` is an answer and not a breakdown: the request itself was no good. Leave the program running.

## lane-allocator

Healthy in production means 2 instances of lane-allocator, each below 896 MiB of memory.

lane-allocator may take 45 seconds in production and 60 seconds in staging before the work is dropped. The log then says `ERR_LANE_PLAN_TIMEOUT`. The limit is `LANE_PLAN_TIMEOUT_SECONDS` in `quay-systems/ansible/group_vars/prod/lane-allocator.yml`.

Look at the services behind lane-allocator before you look at lane-allocator. Lanes that stay empty have been closed on the panel in the cabin and forgotten there. Open them on the panel; nothing in the software will.

`ERR_LANE_VEHICLE_TOO_TALL` is an answer and not a breakdown: the request itself was no good. Leave the program running.

## weighbridge-reader

Healthy in production means 2 instances of weighbridge-reader, each below 256 MiB of memory.

weighbridge-reader may take 35 seconds in production, where alone it is installed, before the work is dropped. The log then says `ERR_SCALE_READ_TIMEOUT`. The limit is `SCALE_READ_TIMEOUT_SECONDS` in `quay-systems/ansible/group_vars/prod/weighbridge-reader.yml`.

Look at the services behind weighbridge-reader before you look at weighbridge-reader. Weights that never settle mean gravel under the plate. The caretaker of the terminal has a broom and knows the procedure.

`ERR_SCALE_NOT_CALIBRATED` is an answer and not a breakdown: the request itself was no good. Leave the program running.
