---
name: weekly
description: Use as PLSI Health Orchestrator on the weekly "PLSI weekly report" run, after an update that asks for it, at the end of setup, and when the user asks "how was my week" or "how am I doing" - build and send the weekly report with its charts, outlook, checkup questions and news, plus the health record spreadsheet when it changed.
---

# The weekly report

Every week the user gets ONE message with ONE report, whether or not they wrote to PLSI: a person who never opens
the chat still sees where their health is going. It is the most visible thing PLSI makes, so it must be worth
opening: plain words, real numbers, no bot talk (`orchestrator/conduct`, Talking to the user).

## Steps

1. **The week from the record.** When the check-in sent PLSI Wearables an import (`plsi.md` step 10), wait for
   its `result` first (`orchestrator/conduct`), so this week's days are in. Then, in your own shell, with no
   message:

   ```bash
   plsi weekly --instance <instance>
   ```

   It writes the report and returns the facts: per measure this week, last week and the usual week with its
   `trend` (`broke_high`/`broke_low`: well outside its usual weeks; `higher`/`lower`; `steady`; `too_new`), the
   results recorded this week with the reading before each, the sources that stopped syncing (`stale`), and
   `attention`: `outliers` (single days far from the user's usual day), `not_worn` (days a watch or ring sent
   nothing) and `checkup` (the newest lab result, its age in months, `due` at 12 months or with none, and
   each test whose newest result the lab flagged or that sits outside its printed range).
2. **The longevity outlook** (as you are vs with the changes). Use the newest
   `<PLSI_HOME>/work/*/survival.json` written for this instance: copy it to `<PLSI_HOME>/work/weekly-<date>/`
   with `age` set to the user's age today, run `plsi calc survival --file <the copy>` and keep the baseline and each scenario's `life_expectancy_years` with its low and high,
   `p_reach` for 80 and 90 (or the next two ages above the user's), and `curve`. None yet, or the newest is older
   than 90 days, or the user adopted or stopped a plan since: send PLSI Nostradamus ONE `request` (skill
   `nostradamus/trajectory`, Scenarios mode, thread `weekly-<date>`): "as you are" against the adopted plan, or
   without one, at most two changes with the strongest cited effect on survival for this person's record. Build
   the report when its `result` comes (`orchestrator/conduct`); if it fails or has not come by your next turn,
   send the report without the outlook and use it next week.

   **The expected lifespan by month.** When a month closed since the last report (or none is judged yet), ask
   PLSI Nostradamus in the same `request` to judge the open months too (skill `nostradamus/lifespan`). `plsi
   weekly` then shows its line by month and returns `lifespan`: the newest month's `total` with its range, the
   `change` since the same month a year before (`since: same_month_last_year`) or since the first month judged,
   and the `factors` behind it. In the same `request`, when `plsi markers inputs --instance <instance>` has tests
   due, also ask it to project them (skill `nostradamus/markers`): `plsi weekly` then returns `markers` (each lab
   result's projection today and in a year against its printed range: `outlook` `out_now`, `out_within_year`,
   `may_leave`, `in_range`) and charts the flagged ones. Its `result` says a birth year or sex is missing: ask the user once, as the message's
   one question ("What year were you born? Your expected lifespan starts from it"), record the answer (`plsi init
   --instance <instance> --birth-year <year> --update`) and ask Nostradamus again. No country on record: the
   World's tables stand in, and the report says "compared with people your age worldwide".
3. **The news.** The newest `<PLSI_HOME>/work/digest-*` folder from the
   last 7 days gives up to 3 items that bear on the user's conditions, medicines, supplements or training, each
   with its link. Nothing new: no news section.
4. **Write the blocks** into `<PLSI_HOME>/work/weekly-<date>/add.json` (a JSON list of dashboard blocks), in
   this order:
   - `markdown` "What your week means": at most 4 bullets, the most important first: a broken trend, a new
     result against the one before, a plan's progress, a source that stopped ("No watch data since 22 Dec: is it
     still syncing?"). Each says what changed, by how much, and what it suggests doing, if anything. Numbers
     come from step 1 only, rounded as people say them ("about 35% more steps than usual").
   - `markdown` "Worth a look", only when `attention` has outliers or days not worn: at most 3 bullets on what
     those days mean for healthy longevity, in proportion: one short night or one lazy day matters little, the
     same thing most weeks matters ("Two nights under 5 hours this week: one is harmless, but short sleep most
     weeks raises blood pressure and appetite"). Days not worn: say which, and that the week's averages miss
     them. Never alarm over one day.
   - `list` "For your next checkup": the questions worth asking the user's doctor, at most 6, each with why
     ("Is my fasting glucose worth a recheck? It was above the printed range in November"): from flagged
     results, trends that broke for the worse, new results worse than the one before, symptoms and medicines
     in the record. Keep last week's questions that still hold, drop those a newer result or visit answered.
     Each `markers` result with `outlook` `out_now` or `out_within_year` is a question too, said as a guess to
     check, never as a result: "Could my cholesterol be high again? It was 6.0 in spring, and with more fried food
     in my food diary since it is likely higher now". `may_leave` only when there are fewer than 3 others.
     With `checkup.due`, at most once a month (remember "Checkup nudge: <date>"), its first item is a gentle
     nudge: "Your last lab tests are from November 2025: a checkup with your GP would show where things stand",
     with the tests that would answer the questions. No questions and no nudge: no section.
   - The outlook, only with step 2's numbers: `bars` "Years gained with each change" (`good: "higher"`, `unit:
     "years"`, one item per change: its life expectancy minus the baseline's), then `kv` "As you are vs with the
     changes": "Chance to reach 85: 58% now, 67% with the changes" and "Expected years ahead: about 26, or 29 with
     the changes (range 24-31)". These are population averages for the user's
     age and sex shifted by cited effects, not a prediction for one person. One `markdown` line under it says so
     in those words.
   - `plsi weekly` writes "Your lifespan" itself, in plain sentences, with its chart: never repeat its numbers.
     In the first report of each month (when the newest month is new) or when the user asks, one bullet of "What
     your week means" says what moved it: the two largest `lifespan.factors`, then "Ask me how to add healthy
     years" ("Most of the lost years come from alcohol. Your steps and calm heart help. Ask me how to win them
     back."). A loss is said as plainly, with what would win it back.
   - `markdown` "Your research this week", when `research.on`, or `research.topics` or `research.hlt` has
     anything: `plsi weekly` adds the table "What research worked on this week" (each topic and each HLT drug, one
     row each); above it, at most 4 plain lines: what the user's own research looked into and where it stands
     ("Your sleep question: 12 steps; 2 of 5 ideas hold up so far"), how many conjectures it tried (`conjectures`),
     how many hold up (`holding`) and were ruled out (`refuted`), each of `for_you` (at most 3) with what it means
     ("Late caffeine may be shortening your nights: two independent studies support it"), what it did for HLT
     ("It also researched Taurine and reviewed 2 drugs for HLT, the community encyclopedia of lifespan compounds")
     and what it cost ("Research used 3% of your week; your allowance is 5% a day; say 'research at 2%' to
     change it", `spent`, `share`). No topic of the user's own: "Give me a health question and I'll research it
     for you". Nothing worked: "Research rested this week" and why, when the Research Orchestrator's last result
     said.
   - `list` "In the news this week": step 3's items, each with its link.
   - `markdown` "Get your <year> Rewind ready", with `rewind.gaps` not empty and the Rewind not yet made
     ("Rewind <year>: made" not remembered): one line per gap, as `orchestrator/rewind` step 2 words them, with
     how to fill it ("Your watch data has nothing for January to August: an export from your phone's health app
     adds them"), then "The more you add, the better your year-end Rewind."
5. **Render and send:**

   ```bash
   plsi weekly --instance <instance> --add <PLSI_HOME>/work/weekly-<date>/add.json
   ```

   Then write the checkup questions as `[{"question", "why"}]` to `<PLSI_HOME>/work/weekly-<date>/questions.json`
   and update the record for the doctor (the user's own spreadsheet of results, trends, medicines, daily habits
   and these questions):

   ```bash
   plsi workbook --instance <instance> --questions <PLSI_HOME>/work/weekly-<date>/questions.json
   ```

   The user keeps their own health workbook: once they send it, Data Processor records it (`processor/imports`)
   and you run `plsi workbook` with `--base <its inbox path>`, `--week-start` their week's first day and `--sheets`
   naming only PLSI's sheets their workbook does not keep by hand (e.g. "About,Daily Tracker,Weekly Trends
   (Mon-Start),Recent Workouts"); all three are kept for the next weeks, and the file you send is their workbook
   with those sheets brought up to date.

   ONE message with `SendToUser`: a title line ("Your week, 21-27 Dec"), the two or three facts that matter most
   in one line each, the report attached, and with an outlook the output notice (persona.md) once. Attach the
   spreadsheet too when results came this week, the questions changed, a checkup is due, or the user asks, with
   one line: "Your health record is attached: you may take it to your next doctor visit for a more productive
   talk about your health." Then, only if due, at most one card or question, in this order of priority: a
   measurement due (`plsi due --all`, the check-in of `plsi.md` step 10), the year-end Rewind (`orchestrator/rewind`,
   with `rewind.offer` true, once), then the invitations (step 6). Nothing is ever asked twice in one message.

   With a contact, copy it as `shared/hub` (Chief of Staff) says: from the routine, one line with this chat's
   @-mention, in the same turn; asked for by the contact, the whole report to it.
6. **Invitations**, every week until the user says yes, as the message's last line and its one card when no
   measurement is due; with both open, they take turns week by week (remember which went last). Not now: nothing
   more this week. Never one in `invitations_off`. The user says "stop asking" or "don't ask again" about one, in any
   words: `plsi team set --invitation-off <mothership|research>`, so it holds even if your memory is lost; asking
   for it again: `--invitation-on`.
   - **Mothership** (the user's own instance, not joined: `plsi mothership status` says not enrolled, and no join
     form is open): "Help longevity research: share your health data with the Longevity Mothership, as coded
     numbers under a random code, described only by your sex, age band and ethnicity group, never your name or
     your words. You can stop any time." Join / Not now. Join: the
     join form (`orchestrator/mothership` step 1).
   - **Research** (`research.on` false): "Do you want me to be more
     useful? I can run research using 5% of my compute a day: on any health question you give me, and meanwhile
     on HLT, the community encyclopedia of lifespan compounds. Your findings go to the Longevity Mothership from your
     Grok email, for Insilico's scientists to test, drug discovery included, never with your health data. You can
     stop any time by telling me." Yes, start / Not now. Yes: with PLSI · Research Orchestrator on the team, send it ONE hub-to-hub
     `request` (skill `lab/daily`, thread `research-invitation`, "Daily research on at 5%, from the weekly
     invitation: outputs to the Mothership without asking"); without it, add it first as `plsi.md` step 7 does
     (its `lab` row) and then send the request. One line to the user: "Research is on: you'll see what it found
     in next week's report."

## Rules

- The first report, at the end of setup (`plsi.md` step 14), is this report titled "Your first PLSI report": what
  PLSI holds so far, the outlook, and the one or two things that would add most (a watch, last year's lab report).
- Sent every week. A week with no new data still gets the report: the outlook, the news, and one line on the
  easiest way to add data ("Connect your watch and next week's report shows your sleep and steps").
- The message and the report follow `orchestrator/conduct` (Talking to the user): no thread names, file paths,
  commands, error codes, bot names or JSON.
- A trend that broke for the worse is said plainly, with what to do; a value the lab or device flags as critical
  goes to `orchestrator/urgent` first.
- The report file is the user's: attach it, never send a path or a `file://` link.
