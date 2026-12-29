---
name: import
description: Use as PLSI Wearables when PLSI asks to import wearable or device data (sleep, resting heart rate, HRV, steps, exercise minutes, VO2max, blood pressure, weight, CGM) - from the user's Open Wearables server, a Google Health pull (wearables/google-health) or an export file - as calendar-month means on the sleep_activity and cardiometabolic maps.
---

# PLSI wearables

Device data arrives by minute or by night; PLSI keeps it as **one calendar-month mean per metric per closed month**, so a map value is a month, not one
night, and predictions are scored on months. The raw data stays where it came from.

## When to use

- A `request` naming Open Wearables and a date range ("Import my wearable data", the first connect, or PLSI's check-in
  asking for a closed month not yet recorded).
- A `request` with an inbox path to a device export: zip, XML, JSON or CSV from a watch, ring, strap, CGM, cuff or
  scale. A FHIR bundle or a value stated in chat is not yours: say so in a `result` so PLSI hands it to the Data
  Processor (`processor/intake`).
- Daily rows from `wearables/google-health` step 4 or `wearables/apple-health` step 4 (a file under
  `<PLSI_HOME>/work/<thread>/`): start at step 2.
- "Keep recent days" (the "PLSI workout" routine): steps 1 and 2 only, then a `result` with `plsi wearables status
  --instance <instance>`; nothing is recorded.

## Steps

A source that is connected (Open Wearables, Google Health, Apple Health) is always pulled: never ask
the user for an export file while one is connected. A pull refused for an expired or revoked grant goes back in a
`result` naming the re-connection step of that source's skill, never as a request for a file.

1. **Read the data.**
   - **Open Wearables** (`plsi refs show open_wearables`; the user's own server, set up by `wearables/open-wearables`,
     read through its MCP connector or the REST API with its key from the secret store; a server on this computer
     only between the start and stop of **Sync on demand** below): list users and pick the one the request names (one
     Open Wearables user per instance, remembered by PLSI). Read the sleep summary, activity summary and time series
     (resting heart rate, weight, blood pressure, glucose) for the range in the request, and write them as daily rows
     (`date,metric,value,unit,source`, the source a kind as in `wearables/apple-health` step 4) in one script under
     `<PLSI_HOME>/work/<thread>/daily.csv`. No server or no key: say so
     in a `result` so PLSI hands it to `wearables/open-wearables`; a 401 or 403: the same, naming the code (its step
     8), with no second read on the same key.
   - **Google Health** (no Open Wearables): pull with `wearables/google-health`, then continue here with its daily
     rows. **Apple Health** (Grok Bot's iPhone connection, or P.R.O.): pull with `wearables/apple-health`, the same way. A source already linked to Open Wearables is read there only, never pulled twice.
   - **Apple Health export** (`export.zip`, any size): never open it yourself; `plsi apple export --file <zip>
     --out <PLSI_HOME>/work/<thread>/daily.csv --workouts <PLSI_HOME>/work/<thread>/workouts.csv` streams it into daily rows (`date,metric,value,unit,source`, the
     source a kind: watch, phone, cuff, scale or other, numbered when one kind has several apps) and lists the record
     types it did not read. Sleep comes as sessions dated by the wake-up day: the night (`sleep_duration`) and naps
     (`nap_duration`) apart; the workouts go to their own file. An export too big to attach in chat comes through the user's Drive, the route
     `orchestrator/conduct` (Files back to the user) uses for large files.
   - **Export file:** open only the inbox path; list metrics, units, time zone, date range and sampling. A CSV
     export (any size, and every file of one app at once: never ask the user to split or batch it) becomes daily rows
     with `plsi wearables daily`: the header and a few rows tell you the date column and its format, and each metric
     the map uses gets one `--column` with how its readings make a day (`sum` for steps or minutes recorded in parts,
     `mean` for a heart rate sampled through the day, `one` for a value the app gives once a day). A reading repeated
     across exports counts once (`duplicates_dropped`); a `one` metric with two values on a day is in `conflicts`,
     a question, never a guess; `--source` is the device's kind (watch, ring, strap, phone, cuff, scale). Binary or
     other formats need an `importer` extension (`plsi ext list`); none installed: ask PLSI in a `result` for the PLSI Engineer (`engineer/extend`),
     then step 5 with `--ext <id> --input <file>`.

     ```bash
     plsi wearables daily --file <export.csv> [--file <older export.csv>] --date-col <column> --date-format <format> \
       --column "<column>=<metric>,<unit>,<sum|mean|max|min|last|one>" --source <kind> --out <PLSI_HOME>/work/<thread>/daily.csv
     ```

2. **Keep the days.** Every pull's `daily.csv` goes into the instance's lasting store first, so a work folder or a
   rebuilt server loses no day already pulled; a day pulled again replaces the older one. `--app` is where it came
   from (`apple-health`, `google-health`, `open-wearables`, or the exporting app in lowercase); each source is kept
   as `<app>/<kind>`. An export's `origin.file_sha256` is the `sha256` that `plsi apple export` or `plsi wearables
   daily` returned.

   ```bash
   plsi wearables keep --instance <instance> --daily <PLSI_HOME>/work/<thread>/daily.csv --app <app> \
     [--workouts <PLSI_HOME>/work/<thread>/workouts.csv]
   ```

   Workouts from another source: write them as `start,end,activity,duration_min,energy_kcal,distance_km,avg_hr,
   source` (local times with their offset, the source a kind); a workout with the same start, activity and duration
   is kept once.

3. **Only what a map uses.** Record only the metrics an installed map has a coordinate for (`plsi maps show
   sleep_activity`, `cardiometabolic`, any user map); everything else (active energy, stand,
   oxygen saturation, walking metrics, ...) stays in the export, listed by name in the `result`; one the user or a
   plan needs goes in the `result` as a `processor/add-map` request, and is imported once the map exists. A five-year export is then about 4 rows a month plus the weight and height readings.

   **Calendar-month means** from the store, by `plsi wearables months` (never by hand): `--metric
   <metric>=mean` for a mean of the days, `weekly` for a weekly total (exercise minutes), `weekly-days-at-least:30`
   for active days; `--through` the last closed month. A month with fewer days than PLSI's minimum (`min_days` in
   the reply) is in `skipped`, never recorded; months after `--through` are in `later`; each row keeps its source
   and its `how`.

   ```bash
   plsi wearables months --instance <instance> --metric sleep_duration=mean --metric exercise_minutes=weekly \
     --metric "exercise_minutes=weekly-days-at-least:30" --through <YYYY-MM> --out months.csv
   ```

   Per metric, group by calendar month (nights dated by wake-up day;
   steps and resting heart rate by calendar day). Use the device's own summary values; never average sleep stages into
   a total. Blood pressure, weight and VO2max stay one row per reading. Map coordinates (`plsi maps show
   sleep_activity`): sleep duration (min), resting heart rate (/min), HRV SDNN (ms), HRV RMSSD (ms, code
   `{system: free, code: sleep_activity.hrv_rmssd}`), daily steps (/d), exercise
   minutes (the device's moderate-or-harder minutes, e.g. Apple exercise time: the month's total / (days in the month
   / 7), min/wk), active days (days with 30 or more of those minutes, / (days in the month / 7), d/wk), VO2max
   estimate (mL/min/kg); `cardiometabolic` for blood pressure and weight. Sleep efficiency has no code: keep it as an uncoded row with a precise label. SDNN and RMSSD
   are different measures: record each under its own coordinate, never one as the other; an HRV that names neither
   stays uncoded unless the device's documentation says which.

   **One source per metric** (the rule every wearables skill follows). A watch, a phone and the apps (Google Health,
   Apple Health, Open Wearables, export files) often carry the same device's data, and their months differ a
   little, so `plsi ingest` does not see them as duplicates; never add or average them. Each metric has ONE primary
   source, stored with the instance: a sleep app (kind `other`) over the watch for sleep, else the device worn at
   night for sleep, resting heart rate and HRV, the watch for
   steps and exercise minutes, else the phone. `plsi wearables months` refuses a metric with two sources and no
   primary (`PRIMARY_REQUIRED`, its sources in `violations`): one clear choice by that rule is set at once, an
   unclear one goes in the step's `question` (per metric, its sources). Months come from the primary only; the
   other sources are in `not_primary`, listed as skipped in the `result`. The label names the app and the kind
   ("Apple Health, watch").

   ```bash
   plsi wearables status --instance <instance>
   plsi wearables primary --instance <instance> --metric <metric> --source <app>/<kind>
   ```

   A `primary` reply with `previous` set (the user changed device or app): the new source's months replace the
   recorded months of `previous` that they cover, in the same ingest (step 5); earlier months stay.

   **Sleep duration is time asleep:** sum only the asleep segments (Apple Health `AsleepCore`, `AsleepDeep`,
   `AsleepREM`, `AsleepUnspecified`), never `InBed` or `Awake`, and merge overlapping segments before adding them up.
   A monthly mean outside 3-11 h, or a jump of more than 2 h between months, means the parsing is wrong: fix it or
   ask, never record it.

   Record **closed months only**: a month still under way is not recorded until it ends. Days that keep arriving
   meanwhile are kept in the store (step 2), and the `result` says once that they become that month's mean when it
   ends. One row per metric and month, never a mean invented for a skipped one. `effective_at` = the month's last day; `original_text` e.g. `Sleep duration
   (calendar-month mean of 30 nights, 2026-09)`. A month already recorded comes back as `duplicate`. A time a
   device or app stamped is `effective_basis: document` (there is no `device` basis); a reading's time the user
   gave is `user_stated`.

4. **Code once per metric, not per row.** One ObservationInput per distinct metric in `labels.json`, normalize, pick
   the candidate that matches the map coordinate when it clearly fits (label, unit, method), and copy its `code` into
   the `code_system,code` columns of every row of that metric. A scale or analyser's impedance readings go to
   `body_composition` (`plsi maps show body_composition`): fat-free or lean body mass is `fat_free_mass` (its LOINC when
   the search finds one, else the map's free code); a reading with no LOINC candidate (the ECW/TBW ratio, a visceral
   fat rating) takes the map's free code as listed there; a muscle mass the device names
   skeletal or soft lean is `muscle_mass` either way, with the device's name in the label. Basal metabolic rate and
   metabolic age are the device's formula from the other readings: not recorded. Units only via `plsi calc convert`.

   ```bash
   plsi normalize observations --in labels.json --out labels.norm.json
   plsi calc convert --map <id> --coordinate <id> --value <v> --unit <u>
   ```

   ```csv
   effective_at,text,value,unit,code_system,code,specimen,kind
   2026-09-30,Sleep duration (calendar-month mean of 30 nights, 2026-09),421,min,loinc,<loinc>,,measurement
   2026-09-30,Resting heart rate (calendar-month mean of 30 days, 2026-09),56,/min,loinc,<loinc>,,measurement
   ```

5. **Dry run, then ONE `question`** for the whole import ("Record 3 months of sleep, resting heart rate and steps,
   Jul to Sep 2026?" Record / Edit / Cancel) with every open code choice and the time-zone assumption; under a
   standing approval for imports, ingest at once.

   ```bash
   plsi ingest --instance <instance> --csv device.csv --dry-run
   plsi ingest --instance <instance> --csv device.csv
   ```

   A metric and month that already has a value (or two in this file) is a conflict: `plsi ingest` refuses it
   (`INGEST_CONFLICT`, the recorded event ids in `violations`). A row of the primary source replaces the recorded
   one: ingest again with `--replace <event id>` for each (repeatable; one ingest under one lock, never a separate
   retraction). Any other row is dropped from the CSV. Never ingest a conflict you did not resolve.

6. **Project and return.** Any ingest makes every saved state stale: project `sleep_activity` (and `cardiometabolic`
   for blood pressure or weight) and every map already listed in `plsi status` `states`, then ONE `result`: counts
   per metric, months covered, months skipped (`skipped` and `not_primary`), months replaced, uncoded rows, every projected map in `states`
   with its hash and the gaps.

   ```bash
   plsi status --instance <instance>
   plsi project --instance <instance> --map sleep_activity
   ```

## Sync on demand

A server on this computer (`OPEN_WEARABLES_API_URL` is `http://localhost:8000`) runs only for a sync. Start it in its
compose folder under `~/open-wearables` (`$s docker compose up -d`, after `wearables/open-wearables` **Docker
running**, which sets `$s`: a computer without systemd does not start Docker by itself), wait until `curl -fsS
http://localhost:8000/openapi.json` answers (up to 2 minutes; still nothing: a `result` naming
`wearables/open-wearables`), have it fetch each connected provider as the guide says, read (step 1), then `$s docker
compose stop`, also when the read failed. Providers keep a short history (Polar about 28 days of sleep), so PLSI's
weekly check-in sends a request every week, a sync only when no closed month is due; each sync's read is kept in the
store (step 2), so a server rebuilt with a new database loses nothing already pulled.

## Rules

- One import, one dry run, one question; never one per metric or per month. Re-imports of an overlapping range are
  fine: `duplicate` rows are already recorded; never set `repeat` for them.
- Never store device ids, account names or emails, GPS tracks, workout routes or file names; the CSV keeps only the
  canonical columns. Open Wearables user ids stay in PLSI's memory, never in a record.
- Consumer devices are not diagnostic: say so in the `result` when a value looks abnormal, and flag it `uncertain`
  (`orchestrator/urgent`) instead of judging it; never treat a CGM, cuff or ring reading as a diagnosis.
- Never compare across devices or HRV methods; a device change is a `note` ("wearable changed 2026-10"), and its
  new primary source replaces only the recorded months it has its own data for (step 3).
