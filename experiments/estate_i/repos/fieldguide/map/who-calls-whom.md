---
title: Who calls whom
checked: 2026-09-07
---

# Who calls whom

```mermaid
graph LR
  bowline --> carrick
  sheetbend --> bowline
  carrick --> bowline
  carrick --> munter
  prusik --> sheepshank
  klemheist --> sheepshank
  clovehitch --> prusik
  clovehitch --> klemheist
  munter --> bachmann
  bachmann --> sheepshank
  turkshead --> bachmann
  turkshead --> constrictor
  zeppelin --> bachmann
  zeppelin --> carrick
  zeppelin --> prusik
  constrictor --> bachmann
  constrictor --> sheepshank
```

## In words

- bowline reaches out to carrick.
- sheetbend reaches out to bowline.
- carrick reaches out to bowline and munter.
- prusik reaches out to sheepshank.
- klemheist reaches out to sheepshank.
- clovehitch reaches out to prusik and klemheist.
- munter reaches out to bachmann.
- bachmann reaches out to sheepshank.
- turkshead reaches out to bachmann and constrictor.
- zeppelin reaches out to bachmann, carrick and prusik.
- constrictor reaches out to bachmann and sheepshank.
- sheepshank reaches out to nothing else of ours.

## Not allowed

- bowline must not be called from zeppelin.
- prusik must not be called from munter.
- klemheist must not be called from zeppelin.
- bachmann must not be called from sheetbend.
- sheepshank must not be called from bowline.
