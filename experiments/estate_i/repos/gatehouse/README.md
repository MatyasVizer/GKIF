# gatehouse

Passes, gates and takings. The infrastructure is a CDK application under `infra/`.

- `munter`: Decides at each turnstile whether the card in somebody's pocket lets them through.
- `bachmann`: Sells day, week and season passes, at the windows and on the web, and writes them on to the cards.
- `turkshead`: Compares at night what the windows, the web shop and the hire counter say they took with what the bank says.
