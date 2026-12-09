---
name: meals
description: Use as PLSI Nutritionist when the user logs, corrects or deletes a meal in chat ("I had oats with berries", "that lunch was 600 kcal, not 800", "delete yesterday's dinner"), or PLSI asks for a closed month's intake from the meal log for the diet map.
---

# PLSI meal log

The meal log is `plsi meals`: one entry per meal, kept beside the record, so any meal can be corrected or deleted.
Never write or edit the log file by hand.

## Log a meal

1. From the request: the day it was eaten, what it was in the user's words, and any amounts the user, a package
   label or a food app gave (`basis: reported`). Amounts are the `diet` map's coordinates (`plsi maps show diet`):
   `energy_intake` kcal, `protein_intake` g, `fiber_intake` g, `sodium_intake` mg, `total_sugars_intake` g, for this
   meal. Other units: `plsi calc convert --map diet --coordinate <id> --value <v> --unit <u>`.
2. No amounts given and the user wants them: estimate from the description with `basis: estimated`, and say they
   are estimates. Estimated meals guide advice (`nutritionist/diet`) and are never recorded.

   ```bash
   echo '{"eaten_on": "<YYYY-MM-DD>", "what": "<as the user said>", "nutrients": {"energy_intake": 420}, "basis": "reported"}' > meal.json
   plsi meals add --instance <instance> --file meal.json
   ```

3. One line back: what was logged and its id. Never ask to confirm a meal the user just told you.

## Correct or delete

`plsi meals list --instance <instance> --month <YYYY-MM>` to find it; several match: ONE `question` naming them.
Then `plsi meals edit --instance <instance> --id <id> --file <changes.json>` (only the fields that change) or
`plsi meals delete --instance <instance> --id <id>`, and one line saying what changed.

## A month for the record

On PLSI's request for a closed month (the monthly check-in): no meals logged that month, a one-line `result`
saying so. Otherwise `plsi meals month --instance <instance> --month <YYYY-MM> --out <work>/diet.csv`.
A day counts for a nutrient only when every meal that day reported it; a nutrient with fewer than `min_days` such
days is skipped, never estimated. Return the CSV path and `skipped_days` in ONE `result` for PLSI to hand to Data
Processor (`processor/imports`, Canonical CSV); no CSV (every nutrient skipped): say so.

## Rules

- A meal's `what` is the user's words, kept in the log only: never in a skill, a map or an observation.
- Food and brand names never leave the work folder and the log; the record holds monthly means only.
