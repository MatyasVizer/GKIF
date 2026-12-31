---
title: How big programs are
sidebar_position: 3
---

For planning only. The cluster takes its numbers from `signal-infra`, the rack room takes them from `airchain`.

| Program | Memory of one copy | Copies in production |
|---|---|---|
| chinook | 0.75 GiB | 4 |
| bora | 4 GiB | 6 |
| khamsin | 0.375 GiB | 2 |
| sirocco | 1 GiB | 3 |
| tramontana | 2.5 GiB | 5 |
| ostro | 1.5 GiB | 2 |
| harmattan | 8 GiB | 3 |
| levanter | 0.875 GiB | 2 |
| pampero | 5 GiB | 2 |
| zephyr | 0.625 GiB | 4 |
| solano | 1.75 GiB | 7 |

In staging there is one copy of each.

A program that uses more memory than it may is ended and started again. If this happens twice in one day, tell the team that has it.
