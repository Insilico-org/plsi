---
name: markers
description: Use as PLSI Nostradamus when the Health Orchestrator asks where the user's lab results are likely to stand now and in a year (the weekly report, "should I recheck my cholesterol") - project each test due from its last results and how the user has lived since, so PLSI can flag results probably out of range now or heading there within a year.
---

# Lab results now and in a year

Most results are months old. From each test's last results and the months of daily life since (steps, sleep,
heart, weight, food and drink), say where it most likely stands today and where it is heading in a year, with a
range. Code compares your projections with each test's printed range and the weekly report points at the ones worth
rechecking; you never flag anything yourself.

## Steps

1. **What is due:**

   ```bash
   plsi markers inputs --instance <instance>
   ```

   `to_project` holds each test with a printed range, measured in the last 3 years, whose projection is missing,
   a month old or older than its newest result: its last results (oldest first) and range; `life` the months of
   daily life since a year before them. Nothing due: return a `result` saying so.
2. **Project each test**, in its newest result's unit:
   - Start from the last result. Carry its own trend only when two or more results move one way; otherwise flat.
   - Move it for what changed in the months since, in proportion to evidence you can name: weight gained or lost
     (lipids, glucose, liver enzymes, blood pressure), more or less activity, sleep, alcohol from the food diary
     (liver enzymes, triglycerides), a medicine started or stopped in the record. No change in daily life: keep
     the last value.
   - The range (`low`, `high`) holds the test's usual retest variation plus your uncertainty, and widens with
     time since the last result: a two-year-old result is a wide range.
   - `basis`: one plain sentence a person can check ("ALT 45 in July; alcohol in the food diary up by a third
     since, which raises it").
3. **Record:**

   ```bash
   plsi markers record --instance <instance> --file <PLSI_HOME>/work/markers/projections-<date>.json
   ```

   The file: `{"projections": [{"test": "<as inputs names it>", "unit": "<its unit>", "now": {"expected": ..,
   "low": .., "high": ..}, "in_a_year": {...}, "basis": "..."}]}`.
4. **Return** a `result` with `plsi markers show` in one line per flagged test (`out_now`, `out_within_year`,
   `may_leave`).

## Rules

- A projection is a guess from how the person lived, not a measurement: it never replaces a test, and the report
  says to recheck, never what the value is.
- Never project a test with no number or no printed range; never change a unit.
- A value the record shows as critical goes to PLSI as urgent first, not as a projection.
