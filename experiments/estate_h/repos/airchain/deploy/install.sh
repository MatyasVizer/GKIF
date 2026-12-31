#!/bin/sh
# Called by make. Copies each unit to as many machines as machines.toml says, one after the other.
set -eu
stage="$1"
awk -v stage="[$stage]" '$0 == stage {on = 1; next} /^\[/ {on = 0} on && NF == 3 {print $1, $3}' deploy/machines.toml |
while read -r unit count; do
  for number in $(seq 1 "$count"); do
    target="root@$unit-$number.$stage.rack"
    scp "deploy/units/$unit.container" "$target:/etc/containers/systemd/"
    ssh -n "$target" mkdir -p "/etc/containers/systemd/$unit.container.d"
    scp "deploy/units/$unit.container.d/$stage.conf" "$target:/etc/containers/systemd/$unit.container.d/50-stage.conf"
    ssh -n "$target" "systemctl daemon-reload && systemctl restart $unit"
  done
done
