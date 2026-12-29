# plsi.life

The Life layer: any modality in, code-normalized observations out, in a deidentified append-only event log per
instance. Commands are listed in `src/plsi/life/commands.py` (`plsi init`, `ingest`, `revise`, `retract`, `normalize`, `events`,
`instances`, `doses planned`, `apple export`, `wearables daily|months|keep|primary|status`, `meals`).

| Module | Role |
|---|---|
| `models` | `ObservationInput` (what the bot writes, with its `Schedule`), the stored `Observation`, `Retraction`, the deidentified `Subject`, `item_key` (one item across its observations) |
| `deid` | profile `plsi-limited-v1`: subject fields, the 90+ rule, the FHIR Patient identifiers held in memory only |
| `store` | `EventStore`: subject.json and events.jsonl (appends under the instance lock), instances init/list/delete, events list, doses planned |
| `importers` | JSON, FHIR and canonical CSV importers -> `Imported` (rows, rejections, warnings); the genome files PLSI keeps but cannot read |
| `methylation` | a methylation beta matrix -> one artifact observation, the betas kept for the clocks (pandas, the clocks extra) |
| `reconcile` | the conflicts of new rows with the record (a month's second mean, a status clash, a stated value a document gives, one draw dated twice) and the status clashes projection and the Mothership package read |
| `ingest` | `plsi ingest` and `plsi retract`: the source readers, dedupe keys, the reconcile step (`--replace`), appends |
| `revise` | `plsi revise`: a new version of one source document against what it said before |
| `normalize` | unit spellings to UCUM, LOINC candidates (NLM Clinical Tables), RxNorm ingredients (`plsi.rxnav`) |
| `apple` | an Apple Health export ZIP -> daily CSV rows (sleep per night, naps apart) and a workouts CSV; the Grok iPhone app's medications read -> medications with their schedule and logged adherence |
| `daily` | `plsi wearables daily`: CSV exports of one app -> daily rows (repeats across exports once), read line by line; closed calendar months with their days |
| `wearables` | the instance's lasting wearable store (`<instance>/wearables/`, private, never in a Mothership package): `keep` (daily rows and workouts, each kept once), `workout_rows`, the primary source per metric, `status` (last day per source, stopped syncs), `series` (each metric's days from one source) and `tracked_days` for the reports, `months` from the primary sources |
| `results` | how a recorded result reads wherever it is shown: its day, value, printed range, whether it is outside it, its group (lab, body, device) and name |
| `meals` | `plsi meals`: the meal log (add, list, edit, delete) and a closed month's reported or computed intake as a `diet` CSV |
| `foods` | `plsi meals food` and `compute`: a meal's nutrients for the user's portions from USDA FoodData Central (basis `computed`) |

Rules:

- Life never imports `plsi.map` or `plsi.policy`. The shipped maps' coordinates are read as raw YAML through
  `normalize.shipped_coordinates()`.
- events.jsonl is never edited: every change is an appended event through `EventStore`; a retraction hides its target.
- Only `normalize` and `foods` make network calls, through `plsi.net`.
- Imports run one way: `deid` -> `units` -> `models` -> `importers` (`apple`, `methylation`) -> `normalize` -> `store` -> `reconcile` -> `ingest` -> `revise`.
