# plsi.reports

What PLSI reports to the user. Code gathers and computes; the Health Orchestrator says it in plain words
(`orchestrator/weekly`, `orchestrator/rewind`). Commands: `plsi weekly`, `rewind`, `lifespan inputs|record|show`,
`markers inputs|record|show`, `workbook`.

| Module | Role |
|---|---|
| `measures` | the record readers every report shares: daily measures as people say them, the food diary's day totals, each month's means, lab and body measurements |
| `weekly` | the weekly report: each measure's week against its usual weeks, new results, and the blocks below in one dashboard |
| `attention` | attention points: days a tracker was not worn, unusual days, whether a checkup is due |
| `lifespan` | the expected total lifespan by month, as Nostradamus judged it, against the average person |
| `markers` | lab results projected to today and a year ahead, against their printed range |
| `research` | the research week: what research spent and did, what held up for the user, the HLT sends |
| `rewind` | the year-end Rewind's facts and the gaps worth filling before it |
| `workbook`, `tracker`, `xlsx` | the health record workbook: PLSI's sheets, the daily-habit sheets, and the xlsx writer that merges them into the user's own workbook |

Imports run one way: `weekly` imports the others, every module may import `measures`, and nothing outside this
package imports it except `plsi.commands`.
