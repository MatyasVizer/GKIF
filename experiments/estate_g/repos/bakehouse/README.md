# bakehouse

Four Python programs for the hours between the last order and the first van. Each has a folder of its own with a `settings.toml`; `[default]` holds for both environments, and the two sections below it add what differs.

## focaccia

Decides which dough goes into which oven at what hour of the night. Everybody in the building calls it the bake planner.

- Squad: Wye
- Release: 3.8.0
- Port: 17210
- Requests: `POST /v3/bake-plans` to add a plan, `GET /v3/bake-plans/{plan_no}` to fetch a plan
- Largest body: 10 MiB
- Time limit in production: 90 s
- Time limit in staging: 140 s
- Setting for the time limit: `bake-plan-timeout`

Before it can answer, focaccia asks bannock, lavash and stollen for data.

The bake planner (focaccia) must never be called by injera.

The head baker may overrule the plan with a grease pencil. The plan on the wall counts, the one on the screen is a proposal.

## lavash

Keeps every recipe with its weights, steps and allergens, and all earlier versions of it. Everybody in the building calls it the recipe book.

- Squad: Teme
- Release: 12.1.6
- Port: 17220
- Requests: `POST /v6/recipes` to add a recipe, `GET /v6/recipes/{recipe_no}/current` to fetch a recipe
- Largest body: 12 MiB
- Time limit in production: 3 s
- Time limit in staging: 8 s
- Setting for the time limit: `recipe-read-timeout`

There is no other program that lavash has to wait for.

The recipe book (lavash) must never be called by chapati.

Weights are for flour at 14 percent moisture. When the mill delivers a damp lot, the bakers correct by hand and nothing in here changes.

## stollen

Counts flour, butter, seeds and everything else on the shelves, and says when to buy more. Everybody in the building calls it the ingredient store.

- Squad: Teme
- Release: 4.7.2
- Port: 17230
- Requests: `POST /v1/goods-in` to add a delivery, `GET /v1/goods-in/{delivery_no}` to fetch a delivery
- Largest body: 5 MiB
- Time limit in production: 18 s
- Time limit in staging: 29 s
- Setting for the time limit: `shelf-count-timeout`

Before it can answer, stollen asks lavash for data. If a call fails, stollen makes 2 retries before it reports an error.

The ingredient store (stollen) must never be called by ciabatta.

Flour is counted by weighing the silo. In a strong wind the silo sways and the number dances a little.

## challah

Prints the label on each bag, with ingredients, allergens and the best-before day. Everybody in the building calls it the label printer.

- Squad: Wye
- Release: 2.13.4
- Port: 17240
- Requests: `POST /v2/labels` to add a label, `GET /v2/labels/{label_no}` to fetch a label
- Largest body: 1 MiB
- Time limit in production: 6 s
- Time limit in staging: 15 s
- Setting for the time limit: `label-print-timeout`

Before it can answer, challah asks lavash and stollen for data. If a call fails, challah makes no retries. The printers keep what they were sent, and each repeat came out as another label.

Allergens are in bold because the law says so. Never restyle a label without the food safety officer.

## Trying things out

`uv run fastapi dev src/<program>/app.py` starts one program. Use the flour from the test silo, please. Somebody once ordered eleven tonnes of poppy seed from a laptop.
