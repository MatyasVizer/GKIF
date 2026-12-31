---
title: Frequently asked questions
origin: derived
derived_from:
  - repos/guestside/zeppelin/on-call.md
  - repos/guestside/sheepshank/on-call.md
  - repos/fieldguide/design-notes/001-two-cutoffs.md
  - repos/fieldguide/reference/ceilings.md
  - repos/fieldguide/reference/cutoffs.md
  - repos/fieldguide/reference/who-answers-where.md
  - repos/fieldguide/how-we-work/new-people.md
  - repos/fieldguide/how-we-work/releasing.md
  - repos/fieldguide/rules/season.md
  - repos/fieldguide/design-notes/004-stopping-lifts.md
  - repos/fieldguide/design-notes/007-gates-in-doubt.md
  - repos/fieldguide/postmortems/fog-at-the-col.md
  - repos/ropeway/docs/bowline-at-the-station.md
  - repos/ropeway/src/bowline/README.md
  - repos/ropeway/src/carrick/README.md
  - repos/snowfield/klemheist/README.md
  - repos/gatehouse/services/bachmann/README.md
  - repos/gatehouse/services/turkshead/README.md
  - repos/gatehouse/infra/bin/app.ts
  - repos/guestside/zeppelin/README.md
  - repos/guestside/sheepshank/README.md
  - repos/guestside/constrictor/on-call.md
  - repos/hillhosts/envoy/edge.yaml
  - repos/ropeway/nix/environments/production.nix
  - repos/ropeway/nix/environments/staging.nix
  - repos/guestside/pulumi/Pulumi.production.yaml
  - repos/guestside/pulumi/Pulumi.staging.yaml
---

# Frequently asked questions

**What is the difference between production and staging?** Staging is a copy without any lift attached, on small machines, with longer cut-offs.

**A document and a deployment file disagree. Which wins?** The deployment file.

**Who do I ask about the gates, or the app?** Gates: Perseus. App: Draco. More on [ownership](ownership-and-contacts.md).

**How fast must I answer the radio?** Within 40 seconds.

**When must evacuation start?** No later than 25 minutes after a lift stops with people on it, unless the drive will clearly start again.

**When may a lift restart after wind?** After a calm period of 17 minutes.

**Can I trust a calm wind reading?** Not in fog at the col: the iced mast reports a perfect calm. See [sheetbend](services/sheetbend.md).

**Why does bowline never retry?** A stop order arriving twice could release a brake applied by hand in between.

**Does the station's red mushroom button need bowline?** No. bowline only learns of the stop afterwards.

**Can the visitors' app stop a lift?** No. zeppelin must not call bowline.

**The gate checker cannot decide. What happens?** The gate opens and notes the card. It gives up after 350 ms in production (900 ms in staging).

**Where is cabin 13?** There is none. The fleet goes from 12 to 14.

**How do I correct a wrong hazard note?** Add a second entry saying it was wrong. Entries are never changed.

**Why is the restaurant cash missing from tonight's reconciliation?** It comes down on the first cabin a day late, as expected.

**How is a child's pass priced?** By year of birth, not age on the day.

**Is turkshead in staging?** No.

**When may I not release?** Saturdays and school holidays. See [releases](releases.md).

**Why does the app show old data at the top station?** There is often no signal; it shows the last thing it saw, with its time.

**May I change a cut-off at night when a guest service times out?** The guest on-call notes ask you not to.

**Why was a text to a foreign number treated as local?** Numbers without a country code are treated as local, which is wrong about one time in five.

**How long are lift logbooks kept?** 430 days.

**What request rate does the edge allow?** It depends on the service and applies per API key: see [limits](limits-and-timeouts.md).
