# The night the recipe book would not open

Night of 17 to 18 September 2026. Bread was late in nine shops and missing in none.

## What we saw

Shortly after eleven the bakers at all sites reported empty screens. The log was full of `RECIPE-504`. The person on standby restarted the bake planner, because it complained loudest. That did not help.

## What it was

Someone in product development was exporting the whole recipe book for a tasting. The export read each recipe with all earlier versions. In production lavash gives up after 3 seconds, and with the export running hardly a request was that quick. All 4 copies of lavash in production were busy with it.

## What saved the night

The head baker in Nantwich has the twelve main recipes in a drawer. They were read out over the telephone.

## What we changed

- An export now reads at night only when somebody has allowed it.
- The page for standby says to look for the deepest 504 and not for the loudest.
- Every bakery has a drawer.
