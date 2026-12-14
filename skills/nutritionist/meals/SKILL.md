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
   ```bash
   echo '{"eaten_on": "<YYYY-MM-DD>", "what": "<as the user said>", "nutrients": {"energy_intake": 420}, "basis": "reported"}' > meal.json
   plsi meals add --instance <instance> --file meal.json
   ```

2. **No amounts:** ask ONCE, in the same reply, for the portion of each food ("About how much: grams, or a cup, a
   slice, a medium apple?"). With the portions, find each food by its generic name (never a brand, the user's other
   words, a date or an amount) and turn each portion into grams: given in grams as they are, else by a measure the
   food lists (`measures`), else ask; never a guess. Then compute and log it:

   ```bash
   plsi meals food --query "<generic food name>"
   echo '{"eaten_on": "<YYYY-MM-DD>", "what": "<as the user said>", "portions": [{"fdc_id": <id>, "grams": <g>, "as_said": "<their words>"}]}' > portions.json
   plsi meals compute --file portions.json --out meal.json
   plsi meals add --instance <instance> --file meal.json
   ```

   Pick the food that is what they ate as prepared (cooked or raw, with skin or not); two that fit equally: the one
   of `Survey (FNDDS)` for a mixed dish, `SR Legacy` or `Foundation` for a single food. A computed meal counts for
   the month like a reported one; `left_out` nutrients are missing for that meal, never zero. `FDC_DEMO_KEY`: once,
   offer the free FoodData Central key (data.gov sign-up) as `FDC_API_KEY` with the secret card. The user does not
   want to give portions: estimate from the description with `basis: estimated`, say they are estimates; estimated
   meals guide advice (`nutritionist/diet`) and are never recorded, so that day does not count for the month.

3. One line back: what was logged, its id and, for a computed meal, its energy and protein. Never ask to confirm a
   meal the user just told you.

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
- Food and brand names never leave the work folder and the log, except a generic food name in `plsi meals food`
  (a public table's search, with nothing about the person); the record holds monthly means only.
