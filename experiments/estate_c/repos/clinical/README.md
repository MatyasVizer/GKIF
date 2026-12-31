# Clinical

One .NET solution for the measured values. The people who wrote it sit next to the vets, and it shows in the names.

- `result-store`: holds one sheet per sample with all measured values, including those that no vet has looked at yet.
- `reference-ranges`: knows which values are normal for which species, breed and age.
- `review-queue`: finds results that a machine should not release on its own and puts them in front of a vet.
