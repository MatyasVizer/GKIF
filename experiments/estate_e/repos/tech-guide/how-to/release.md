# How to release

1. Change the version where the program keeps it (`version.rb`, `mix.exs`, `__init__.py` or `package.json`) and in the deployment file.
2. Bring the README and this guide up to date in the same week.
3. Deploy to staging and ask a depot to try it. machine-pulse and credit-watch have no staging, so read the change twice.
4. Deploy to production in the morning, never after lunch.

Anyone may roll back a release within 90 minutes. Later than that, ask the team first, because customers will have signed things.

<sub>Last read through on 2026-10-12</sub>
