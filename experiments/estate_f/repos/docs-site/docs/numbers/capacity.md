# Capacity

What production has. In staging there is a single small copy of each program with an interface.

| Program | Replicas | Memory per replica | Largest body |
|---|---|---|---|
| consigndesk | 3 | 1 GiB | 30 MiB |
| cratework | 2 | 0.5 GiB | 5 MiB |
| frontroom | 6 | 1 GiB | 4 MiB |
| gavel | 8 | 3 GiB | 1 MiB |
| guideprice | 2 | 1.5 GiB | 16 MiB |
| hammerbill | 2 | 1 GiB | 2 MiB |
| lotbook | 5 | 4 GiB | 24 MiB |
| paddleroll | 3 | 1 GiB | 8 MiB |
| provena | 2 | 2 GiB | takes none |
| sellerpay | 2 | 1 GiB | 3 MiB |
| wantlist | 2 | 0.5 GiB | takes none |

Memory is ordered in steps of half a GiB, because Container Apps sells it that way.

---

*Page reviewed 2026-12-22*
