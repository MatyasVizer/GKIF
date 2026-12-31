---
title: What the edge lets through
sidebar_position: 4
---

Whoever comes from outside passes HAProxy and shows a key. The app has one, so has every studio and every partner. The numbers hold for one key.

| Program | Requests per minute | Largest body |
|---|---|---|
| chinook | 640 | 1MB |
| bora | 12,500 | 2MB |
| sirocco | 1,400 | 3MB |
| tramontana | 1,700 | 80MB |
| ostro | 480 | 250MB |
| levanter | 150 | 8MB |
| solano | 7,500 | 5MB |

Too many requests get a 429, too large ones a 413. In both cases the program itself hears nothing of it, so do not look for it in its log.

zephyr cannot be reached from outside at all, for the accounts are nobody else's business. It checks the size of a body itself.
