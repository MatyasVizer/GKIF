# Bringing out a release

Mornings only. By noon the first orders for the next night are in, and we want to see them arrive.

1. Give the release its number in the build file, and the same number in `cloudformation.yaml` or the two manifests.
2. Deploy to staging and bake a night there. ciabatta has no staging, so compare its forecast with the old one by hand.
3. Deploy to the bakery in Nantwich alone. The trial run there takes 40 hours, which covers two nights.
4. If the bakers in Nantwich are content, deploy to all others.
5. Correct the notebook and the README. Do it on the same day, or it will not be done.
