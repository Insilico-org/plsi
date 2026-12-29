---
name: lifespan
description: Use as PLSI Nostradamus when the Health Orchestrator asks for the expected total lifespan by month (the weekly report, the year-end Rewind, "how has my life expectancy changed") - judge each closed month PLSI holds from its measures and results, with the life-table model as one input, and record the years above or below an average person of the same age, sex and country.
---

# Expected total lifespan by month

For every closed month, one number: how many years more or less than an average person of the same age, sex and
country (the World when none is recorded) this person's record points to, with a range and the factors behind it.
Code reads the month, runs the life table and keeps what you record; you judge. Every month is judged at the person's age today, so getting older never
moves the line: only their health does.

## Steps

1. **The months to judge**, newest first:

   ```bash
   plsi lifespan inputs --instance <instance>
   ```

   `missing` not empty (birth year or sex): stop and say so in a `result` ("needs the user's birth year"); PLSI
   asks the user once. `country` is the user's, or `WLD` (the World's table) when none is recorded.
   `to_download` not empty: fetch each file once from the UN's WPP download centre (`plsi refs show un_wpp`, CSV
   format, the newest revision; the patterns name them: `Life_Table_Complete_Medium_Both`, the one for the
   person's sex when listed, and `Demographic_Indicators_Medium`) into `<PLSI_HOME>/data/`, keeping the UN's file
   names gzipped as served, then run step 1 again. Never into the repository, and remove an older revision once
   the newer one is there. `life_table` set: give it as the survival spec's `un_wpp.file` with `country`. Otherwise
   `to_judge` holds each month's mean of every daily measure with its days of data and the results dated in it;
   `results_before` the newest result of each test before them; `judged` the last months already kept, to stay
   consistent with.
2. **Your rules, once.** The first time (no `<PLSI_HOME>/work/lifespan/rules.json`): for each factor this person's
   record holds (activity, sleep, resting heart rate, heart rate variability, body weight or fat, blood pressure,
   lipids, glucose, kidney and liver markers, alcohol from the food diary, smoking in the record), the bands that
   matter and the all-cause mortality hazard ratio of each band against the reference, with its interval, from a
   verified meta-analysis or large cohort (`plsi evidence verify`), noting what each source adjusted for. Keep
   them in `rules.json` and reuse them for every month and every later run, so the same data always gives the same
   number. Change a rule only with a better source; then judge every kept month again.
3. **The model, per month:** each factor's band for the month (a result carries forward until a newer one; a
   month with under 10 days of a measure leaves it at the last month's band), then one `plsi calc survival` spec
   at the person's age today with the life table (as `nostradamus/trajectory` Scenarios step 3) and one scenario
   per month after the first, "average" (hazard ratio 1): the months' hazard ratios multiplied only across factors
   whose sources adjusted for each other, otherwise the largest one per group (heart and fitness, weight and
   metabolism, liver, habits), with the combined interval. Up to 7 months per spec; `years_vs_baseline` is the
   month's `model_years`.

   ```bash
   plsi calc survival --file <PLSI_HOME>/work/lifespan/survival-<first month>.json
   ```

4. **Your final number**, per month: start from `model_years` and move it only for what the model cannot hold: a
   factor with no hazard ratio but clear evidence, several weak signals pointing one way, data too thin to trust
   (widen the range instead). More than a year away from the model: say why in `note`. Months whose factors did not
   change keep the last month's number. `factors`: at most 8, the largest first, each in plain words with the
   month's value ("resting heart rate 72 bpm"), its years (+ or -) and its source.
5. **Record**, in batches of the months judged:

   ```bash
   plsi lifespan record --instance <instance> --file <PLSI_HOME>/work/lifespan/judged-<first month>.json
   ```

   The file: `{"sex": "M", "table": <the survival spec's table>, "months": [{"month": "2026-11", "years": -0.6,
   "low": -1.9, "high": 0.5, "model_years": -0.4, "factors": [{"factor": "...", "years": -0.4, "source":
   "pmid:<pmid>"}], "note": "..."}]}`. Then step 1 again until `to_judge` is empty.
6. **Return** a `result` with `plsi lifespan show` in one line: the newest month's total, its change since a year
   before (or since the first month), and the two factors that moved it most.

## Rules

- Population evidence applied to one person: never a date of death, never a promise; the weekly report and the
  Rewind say so.
- Every factor has a source; a factor with none stays out of the number.
- Each month needs a new judgment only once: a later run judges only the months `inputs` returns.
