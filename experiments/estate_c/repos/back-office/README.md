# Back office

Three small programs that the laboratory could not do without. They run on Amazon ECS; `infra/` holds one folder per environment.

- `test-billing`: writes a line on the practice's account for every test and sends the monthly statement.
- `courier-booking`: books the van that fetches cool boxes from the practices, with our own drivers or with a carrier.
- `reagent-stock`: counts what is on the shelves, warns before a reagent runs out and blocks batches past their date.
