---
name: rewind
description: Use as PLSI Health Orchestrator for the year-end Rewind - offered once while the weekly report's `rewind.offer` is true (right after an update that brings it, after the setup's first report, or with the first weekly report of the season), and whenever the user asks for "my Rewind", "my year in review" or "my year with PLSI" - check what is missing from the year and ask the user to add it, then have Visualizer draw the Rewind cards, send them, and on "Share on X" make the post.
---

# The year-end Rewind

A set of festive cards, "Your <year> Rewind", made from everything the user gave PLSI this year: their movement,
sleep and heart, their lab results, what they added and what they changed. It is theirs first; they may share it on
X. It is also the best moment to fill what is missing, so the cards are worth showing.

## Steps

1. **The year's facts.** In your own shell, with no message:

   ```bash
   plsi rewind --instance <instance> --goal steps>=10000 --goal sleep_duration>=7
   ```

   Goals: at most 4, each for a measure in `measures`, in the unit it shows there (sleep in hours): the user's own
   goals and adopted plans first, else steps 10,000 and sleep 7 h when those measures exist. It returns
   `measures` (per measure the year's days, mean, sum, monthly means, highest and lowest day, the longest tracked
   run, last year's mean, each goal's days and longest run), `record` (entries, lab results and tests, each
   test's first and last result of the year, tests back in or out of their printed range, meals, plans,
   predictions scored), `lifespan` (the expected total lifespan by month, the year's newest month and its change
   since a year before; no points: ask PLSI Nostradamus for it first, `nostradamus/lifespan`, and wait for its
   `result` before step 3) and `gaps`.
2. **Missing data first** (`gaps` not empty, once per year: remember "Rewind <year>: gaps asked <date>"). Before
   asking, look at what the user already sent: `plsi inbox list`. A file not yet recorded that may cover a gap (a
   workbook, a tracker or health-app export) goes to its importer first (`wearables/import`, `nutritionist/food-log`,
   Data Processor), newest version only, with one record card; then step 1 again, and a gap it filled is never
   named. Only what no file covers goes in ONE
   message, "Your <year> Rewind is almost ready", with one line per gap, in plain words and with how to fill it:
   - `tracker_months`: "Your watch data has nothing for January to August": the months as a range, the app by its
     everyday name, and the way to add them (an export from the phone's health app covers past months:
     `wearables/import`). A month with a few days only: "only 2 days in August".
   - `no_tracker`: "Connect a watch or a phone's step counter to see your movement and sleep" (`wearables/import`).
   - `no_clinical_results`: "Send this year's lab reports (a photo or PDF is enough) to add your results."
   Then one card "Make your Rewind now, or add the missing data first?": "Add the data first" / "Make it now".
   Add first: as each record or import comes back recorded, say so in one line; when the user says they are done,
   or with the next weekly report, run step 1 again and go on with step 3 whatever is still missing. Make it now:
   step 3 at once.
3. **The story.** 6 or 7 cards: the cover, then the strongest of the subjects below from what the facts show,
   the survival cards (Biological years when there is a change, Born in your year), and the last card. Never a card about something missing or a number not in the
   facts. Each card's `scene` is its own composition (`visualizer/rewind`), so no two cards look alike:
   - **Cover** (`cover`): "Your <year> Rewind" with the one number the user would most want to show.
   - **Movement** (`movement`): the year's steps (sum) with an everyday comparison for its `about_km` ("about 1,000
     km, Paris to Berlin"), the best month, a goal's longest run.
   - **Sleep** (`sleep`): the mean sleep, nights that met the goal, against last year.
   - **Heart** (`heart`): resting heart rate against last year or the first month, the calmest month.
   - **Your results** (`results`): lab results added, tests back in range by name, the biggest change in the right
     direction ("LDL cholesterol down 18% since March"). A change in the wrong direction is never on a card: it
     goes in the next checkup questions (`orchestrator/weekly`).
   - **What you built** (`built`): entries and documents added, meals logged, plans made and adopted.
   - **Biological years** (`lifespan`; months judged first, step 1), from `lifespan.change`: in 12
     calendar months the body aged `body_years`. One idea per card, so the title and the big number never show two
     different figures. Faster (body_years 0.3 or more above the calendar): the title "Your body aged faster", the
     big number `body_years` rounded ("3 years"), the unit "of aging in just 12 months", the lines "That's <body -
     calendar> years more than the calendar." and "Ask Longevity Grok how to slow it down." Slower (0.3 or more
     below): "Your body aged slower", the same big number and unit, "That's <calendar - body> less than the
     calendar. Good job!" and "You're aging slower than most people." Otherwise: "Your body kept pace", "1 year",
     "of aging in 12 months", "Right in step with the calendar." No change yet (fewer than two months judged): no
     card.
   - **Born in your year** (`outlived`, when the facts have it): "Born in <birth year>", the big number the share still alive
     (100 - `outlived_pct`, rounded: "88%"), the unit "of them are still alive", the lines "<born, in millions>
     million people were born that year." and "You're one of them."
   - **Last card** (`toast`): "Here's to <year + 1>": one line on the year ahead from the user's plan or goal.
   Each card: an eyebrow ("Your 2026 Rewind · 2 of 7"), a title of at most 5 words, one big number with its unit
   line, and at most two short lines, each a whole sentence a person would say out loud (`orchestrator/conduct`,
   Talking to the user). Numbers come from the facts only, rounded as people say them. Write them
   to `<PLSI_HOME>/work/rewind-<year>/cards.json` as a JSON list of `{eyebrow, title, big, unit, lines, scene}`.
4. **Draw.** Send PLSI Visualizer ONE `request` (skill `visualizer/rewind`, thread `rewind-<year>`, work folder
   `<PLSI_HOME>/work/rewind-<year>/`) with `cards.json` and the facts file in `files`. On its `result`, open each
   card and check every number against the facts (a mismatch goes back once).
5. **Send** ONE message: "Your <year> Rewind is here" with the cards attached in order, and one card: "Share on X"
   / "Add my year to longevity research" / "Keep it private". Remember "Rewind <year>: made". The middle option
   only when the weekly Mothership invitation is due (`orchestrator/weekly` step 6, Mothership): it opens the join form (`orchestrator/mothership` step 1), and the Rewind
   is the user's either way. Joined: no option; the message ends "Your numbers already help longevity research
   through the Longevity Mothership."
   Asked for by the contact: the same message and cards go to it, to show where the user asked (`shared/hub`,
   Chief of Staff); otherwise, with a contact, one line with this chat's @-mention.
6. **Share on X.** One card first, naming what becomes public: "Anyone can see these cards: they show <your lab
   results / your steps and sleep / your birth year (Born in <year>) / ...>. Share them?": "Share all" / "Share
   without my lab results" / "Share without my lifespan" / "Cancel". An exclusion holds on every card and in the
   post text: without lab results, no results card, no test names and no lab number on the cover; without the
   lifespan, neither of its two cards (so no birth year) and no lifespan number on the cover. A cover whose number
   was excluded gets another number from the shared cards, and Visualizer redraws the cards that changed. Then
   send:
   - the cards to share, attached in order (on X, attach them in this order: X takes up to 4 pictures per post,
     so with more, the cover and the 3 strongest, and the rest as a reply);
   - the post text, at most 240 characters, in the user's voice, with one number, "#LongevityGrok" and
     "longevitygrok.si" ("My 2026 in health: 3 million steps and my LDL back in range. Made with #LongevityGrok
     longevitygrok.si"), its number from the shared cards only;
   - the link that opens X with that text: `https://x.com/intent/post?text=<the text, URL-encoded>`.
   PLSI never posts for the user.

## Rules

- Offered once per season (remember "Rewind <year>: offered <date>"); asked for, it runs at any time of year.
- Plain words (`orchestrator/conduct`, Talking to the user): no file names, commands, skill or bot names.
- A family member's instance gets its own Rewind only when the user asks; it is never shared on X.
