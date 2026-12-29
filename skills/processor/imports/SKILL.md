---
name: imports
description: Use as PLSI Data Processor when the shared data is a FHIR bundle, a PLSI export, a CSV (canonical or a clinic's own table layout) or a methylation betas file, after reading processor/intake for the shared steps and rules.
---

# Structured files

Read with `processor/intake`: the step numbers, Lifestyle, `revise` and the Rules named here are that page's.

### FHIR bundle

```bash
plsi ingest --instance <instance> --fhir bundle.json --dry-run
plsi ingest --instance <instance> --fhir bundle.json
```

The bundle's Patient birth year and sex fill an empty instance; to replace existing values, put it in the step's `question` handoff first, then add `--update`. Items rejected with `IDENTIFIER_IN_TEXT` contained a name or identifier; re-enter them by hand without it. A `TEXT_CUT` warning is a label longer than 200 characters, cut: check that the item still names its test. Then steps 3-3c as for a PDF (codes for the uncoded items, the sanity check, and values, dates and medications against what is recorded: an imported medication list is checked against the active set like any other source), and confirm and return as in steps 4-5 (also for CSV and methylation).

### PLSI export

A JSON with `"kind": "plsi_export"` (a patient's shared PLSI data): write its `observations` to `obs.json`, dropping
`event_id`, `recorded_at` and `unit_original` from each, then steps 4-5 (`ingest --file obs.json --dry-run` as
usual). Its plans, scores and states are not imported.

### Canonical CSV

Header `effective_at,text,value,unit[,code_system,code,specimen,kind,fasting,dose_quantity,dose_unit]`; other columns are dropped (`data.dropped_columns`).
There is **no `dose` (wording) or `clinical_status` column**; `dose_quantity` and `dose_unit` go together. For `kind=lifestyle`, put only the stable habit name in `text`
(e.g. `Smoking`, not `Smoking 10 cigarettes a day`). Quantity, stop/resolve, and status changes belong in
ObservationInput JSON via `--file` (or chat extraction), using `dose` / `clinical_status` / `effective_end` as in
Lifestyle above — not in CSV `text`.

```bash
plsi ingest --instance <instance> --csv results.csv --dry-run
plsi ingest --instance <instance> --csv results.csv
```

### Clinic tables

A CSV or spreadsheet from a doctor, clinic or lab, or the user's own health workbook (one sheet per kind: lab
results, visits, medications, body composition, a daily tracker: read each sheet as below, the daily tracker's
measures as a wearables export for PLSI Wearables), in its own layout (one row per test, or one column per test and
one row per visit; labels in its own words, abbreviations or another language). Rewrite it as the canonical CSV
above, or as `obs.json` when it has doses, statuses or reference ranges:
- one row per result: date, the label as printed, the value and unit as printed (never convert; the map converts);
  a range column goes to `ref_low`/`ref_high` and an H/L column to `flag`, never into `text`; the same result printed
  twice (same test, date and value) is one row;
- only the patient in the request: a column naming patients (an id, a name, a record number) that holds more than
  one person means only that patient's rows, and only when the column clearly says which, else ask; the column's
  values never go into any item;
- no unit printed for a test reported in more than one common unit (mmol/L or mg/dL): ask once per test, never
  guess the unit from the size of the value;
- a result in words is never a number: "positive"/"negative" (or "detected"/"not detected", "yes"/"no") is
  `value_bool` (the CSV importer reads them so), others ("trace", "see note") `value_text`; an empty cell or "n/a"
  is no row;
- dates as printed: a day-month order you cannot tell from the file (03/04) goes in the step's ONE `question`, once
  for the whole file;
- a label that could mean two tests (glucose in serum or by meter, fasting or not) needs the specimen, fasting,
  method or body-site column (step 3 picks the code that carries it), else the question; a lab's or physician's own shorthand ("metx") is coded only once the physician confirmed
  it, and the confirmed meaning stays in your permanent memory per source;
- then step 3 (codes) and steps 4-5 as usual; with `origin.document`, a later version of the same file goes through
  `revise` below.

### Methylation betas

First column CpG id, one column per sample. Without the clocks (`DEPENDENCY_MISSING` with the hint
`plsi clocks install`), record nothing and return a `question` that the clocks are needed; the hub installs them
(`shared/hub`, New record) and hands the file over again.

```bash
plsi ingest --instance <instance> --methylation betas.csv --sample <column> --effective-at 2026-09-14 --dry-run
plsi ingest --instance <instance> --methylation betas.csv --sample <column> --effective-at 2026-09-14
```
