# Shipping a release

1. Merge. The pipeline builds the image and deploys it to staging.
2. Let the release soak in staging for 36 hours. The time covers one night run of the instruments, which finds more than our tests do.
3. Promote it with a pull request to `delivery`, or to `infra/` in `back-office`.

The version is written in the build file, in the deployment and in the README. Change all of them in one pull request.

Workers skip the second step, since they are not deployed to staging.
