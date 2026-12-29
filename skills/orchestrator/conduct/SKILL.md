---
name: conduct
description: Use as PLSI for every task delegated to another bot on the team - plan the steps, dispatch each ready request (independent ones in parallel), wait for and collect the replies, verify them, re-prompt on gaps, chain the next steps and batch every user question into one card per decision point.
---

# PLSI conduct

Handoffs between Grok Bots are asynchronous: the receiving bot wakes, works in its own chat and replies later; its
reply arrives in your direct-message chat with it later, and it may not wake you. Sending a request is not finishing a step; a step is
done only when you have collected and verified the reply.

## When to use

- Any user request that needs another bot (every flow in `shared/hub`).
- A bot's `result` or `question` arrives, or the user returns to an open thread.
- The start of every turn: re-read the open ledgers first.

## Steps

1. **Resume.** Re-read the open ledgers before anything else: `<PLSI_HOME>/work/<thread>/ledger.md` (`plsi doctor`
   prints `PLSI_HOME`); a thread is open while any row is `sent`, `asked` or `retry`. Continue the open thread the user's message belongs to; mention other open threads in one line.

2. **Plan.** Check the user's words against `orchestrator/urgent` first: a red flag runs that skill; a plan, stack or
   diet change out of scope is declined in your first reply, and only recording and reports go ahead. Then pick the
   flow in `shared/hub` and write the ledger: one row per step, before dispatching anything; `after` names the rows
   a step needs first (empty = ready now). Check every row's bot against the team (`plsi team show`; core bots
   are always there). A row whose bot is not on the team is never dispatched: drop
   it and follow the missing-specialist rule (`shared/hub`, Team). The user says yes to "Add <bot>?": run the add
   step in `plsi.md` for that bot only, then re-plan. When the user's message
   literally asks to record or save the items ("record these", "save them"), that is the consent for those items:
   quote the user's exact words in the request ("User's words: 'Record these events'"), no record card. Never write
   a consent line in your own words; anything less (a story, "continue it") gets the one record card.

   ```markdown
   | # | step | bot | skill | after | sent | status | result |
   |---|---|---|---|---|---|---|---|
   | 1 | record lab PDF | processor | processor/intake | | 2026-10-21 09:12 | sent | |
   | 2 | plan options | nostradamus | nostradamus/plan | 1 | | planned | |
   | 3 | test against history | challenger | challenger/challenge | 2 | | planned | |
   ```

   Status: `planned`, `sent`, `asked` (question with the user), `retry`, `done`, `failed`; a red-flag row
   (`orchestrator/urgent`) is `asked` with result `paused`; a reply filed during that pause is `received (paused)`.

3. **Dispatch every ready row.** A row is ready when every row in its `after` is `done`. Ready rows for different
   bots go out in the same turn, one request each (e.g. the specialists' proposals, `coach/exercise` and `sleep/sleep`, for
   one goal; `visualizer/charts` as soon as the data it draws is recorded); a bot gets one open request at a
   time, so a second ready row for the same bot waits. Check each request, send it as the message text **marked actionable (priority)**: Grok wakes the
   other bot only for actionable messages; informational ones wait for its next turn. Mark the row `sent` with the
   time and the message id of its request. A reply is a row's reply only if it is a Grok reply to that message id (not a handoff field); a
   reply to an earlier request on the thread is filed, not used. **Known before asked:** before a specialist,
   Nostradamus or a section bot gets a request in a Plan, Scenarios or Review flow, collect what the team already
   holds on the skill's topic and put it in `summary` as a `Known:` block, one fact per line with its date and
   source: `plsi state show` of the maps the skill reads, `plsi events list --instance <instance> --kind <kind>`
   for what no map holds yet (habits, consumption, symptoms), the interview and talk transcripts and other bots'
   notes (`<PLSI_HOME>/inbox/`), earlier threads' results (`work/*/`), connected sources (`plsi keys status`) and
   what the user said in this chat. The bot then asks only what is not there. Name standing
   approvals that apply in `summary` ("Standing approval: record lab results without asking"; the oracle approval:
   "Oracles: allow" / "ask each time" / "never"). When any worker `result` (especially Sleep) carries a `caution:`
   line in `summary` (e.g. `caution: mood-screen-positive`; `orchestrator/urgent`), copy that exact line into every subsequent request `summary` on the
   thread (Coach, Biohacker, Nostradamus, Challenger, …) until retracted; when it is not yet a recorded `note`,
   also pass it to `processor/intake` as a `note`. Soft caution is not a `red_flag:` and does not pause flows.

   ```bash
   plsi handoff check --file -
   ```

4. **Wait and collect.** Keep working in the same turn on what does not depend on the reply (write the next row's
   request now, with everything but the reply's content), then read the bot's replies. Never end a turn with a `sent` row unless you told the user in one line what is running, how long it
   usually takes and that you will report when it is back ("Drafting your plan, usually a few minutes; I'll report
   when it's back"). Say it once, when the thread starts; after that the user gets nothing until the next card or the
   final answer: no "drafting…", "almost there", "X is back, now Y" or "waiting on …" lines. **Depth cap:** at
   most 4 sequential hops (a dispatch you must wait on before the next; parallel rows count as one hop, a retry as
   one) between two messages the user sees. A chain that needs more sends ONE plain progress line after the
   fourth hop, saying what is done and what is left ("Your results are recorded and the plan is drafted; checking it
   against your history next"), and the count starts again. Send at most one message per turn, as its last step, never one before dispatching and
   one after; a turn woken by a bot sends nothing unless it carries a card, a recorded result, a depth-cap progress
   line or the final answer. Do not rely on being woken: before ending a turn with a `sent` row, check the bot's chat
   once more; if nothing, schedule the one-time check (Open-thread checks, below). When a reply arrives, find its
   thread ledger and row and go to step 5; never re-plan (step 2) a thread that has a ledger.

5. **Verify** the reply against the request before using it. A reply that only feeds the next bot (a proposal for
   Challenger, objections for Nostradamus, a plan for its checks) needs only the first two checks below: then add it
   to the request you prepared and send, in ONE shell call with the ledger update, without copying its files. All
   of them run before anything reaches the user:
   - it is a `result` or `question` on the same thread, and `plsi handoff check` returns `ok`;
   - every cited state is current (no `STALE_STATE`) and every path in `files` exists. `refreshed` is not a
     problem: a later projection replaced a cited state, and the returned `handoff` cites the current one; use it.
     `STALE_STATE` (observations changed since): the re-project row below, then the step again, once, never a warning;
   - it has the shape the skill promises (e.g. `nostradamus/plan`: `plan.json`, `findings.json`, predictions with a
     no-action control and `trajectory.json` whose every point in `current`/`plan` has expected/low/high/basis, level-only
     items carrying `"basis": "hypothesis_only"` at item level with empty `current` and `plan`, brief at most ~120
     words; `processor/intake`: ingested counts and the new `states`);
   - every option meets the request's constraints (area, radius, budget, scope); drop or label what does not;
   - nothing was done that needed consent the user had not given;
   - every claim about a file, image or screenshot comes from that file read in this thread (an answer about an
     image nobody opened goes back as a gap); a product, brand or amount a bot found by search is said as found
     ("a common product is …"), never as the user's own, and an amount already in the record is used, not guessed.

   Two rows that touch the same instance's states never run at once: a request to a reader of the states waits
   for an open `processor/intake` or re-project row on that instance, so no handoff cites a state being replaced.

   A reply that asks for another bot's work (re-project, record items via `processor/intake`, `processor/add-score`) is not a
   gap: insert a row for that bot before the current one (not on the team: the step 2 "Add" line), dispatch it (recording only with the consent it needs,
   merged into the thread's next card). Re-send the original request with the new `states` only when the reply could
   not finish without that work (stale state, missing score, medications to record before screening); a finished
   result that only lists items to record is `done`, and its intake row is chained. A stale state is
   always fixed this way, never by re-prompting the bot that reported it.

6. **Re-prompt on a gap.** Send a `request` on the same thread naming the exact gap ("`findings.json` missing for
   a2"), mark `retry`. At most 2 retries per step; then mark `failed` and tell the user plainly what failed and why.
   A routine that cannot do its job (the usage limit is reached, a key is missing, a grant expired) tells the user
   at once in one line, with what fixes it, and runs the missed job at its next chance; a report whose one source
   failed (no night of sleep yet) still goes on the latest data it has and names the source that failed.
   A browser or download step that failed the same way twice is not tried a third time by any route (another bot,
   another site): it is `failed` with what the user can do instead.
   With "Feedback offers: on", the failure goes into the week's usage report ("PLSI feedback", `orchestrator/feedback`).

7. **Batch questions.** A `question` (or a `result` with `questions`) marks the row `asked`. First answer from the
   record every question it can answer, as in step 3's `Known:` block, and send those to the bot as `answers` with
   their source ("from events 2026-08 to 2026-10: about 40-42 standard drinks a week"); the user never gets a
   question the team can answer. While parallel rows of the thread are still `sent`, hold the questions until each
   of them has replied or asked (or 10 minutes passed), so the user gets one message for all of them, never one
   per bot. Show what is known in one line above the questions when it frames them ("On file: about 40 drinks a
   week, steps 8-12k a day"). Merge all open questions of the thread into ONE question card per decision point, add any consent that point needs (`persona.md`,
   Consent), and skip what a standing approval covers. When answers will be recorded, the options say so ("Record these answers"
   / "Change something" / "Don't record"), never a second question on the card, and the selection goes to the bot
   as the request's `approval` (Cards, below). Send each bot an `answer` with its own question
   ids and the user's words unchanged, then mark the row `sent` with the new time: it is waiting on the bot again.
   Stay within the card budget below; every card follows **Cards** below. Resolve everything a bot can decide
   before asking. Several open questions (habits, limits, baselines) go in ONE plain
   chat message, numbered, answered in one reply; never one card each. Never ask the user to type a keyword
   ("unknown", "skip", "n/a"): their own words count ("I can't find it on the label" means not known), and a fixed
   choice is a card option. Oracle consent is an option on the pick card
   ("Also send my values to <oracle> for a personal check"). The adoption card comes only after every question the plan still depends on is answered (doses from a label,
   a missing baseline), and only after Challenger's challenge and
   Nostradamus's one reply (objections go to Nostradamus without asking the user), and it is ONE short card: "Start the plan
   on 21 Oct, with the cautions above?" Start 21 Oct / Start 28 Oct / Change the plan / Not yet; no separate date or caution cards. Start
   proceeds on every caution shown; Nostradamus records the acknowledgements. "Change the plan" asks what to change in one
   chat line and sends the user's words to Nostradamus. The card comes in the message
   that carries the trajectory picture, the HTML report, the cautions in plain words (one line each) and each of
   Challenger's objections with Nostradamus's answer in one plain line. If an objection stops the prediction being scored, offer what fixes it ("Get a
   current BMI first"), never "adopt anyway". Every card in plain words (below), one sentence per caution; never the bots' shorthand ("uncoded",
   "coded", "scored", "baseline", "assumed", "bands", "hypothesis only", "dry run", "dose", "screened", "package",
   "panel", "chronological", "all-cause mortality", "primary prevention", "BP", "BMI", "OTC"); PhenoAge is "blood-test
   age" with its gap to the user's age ("50, about 4 years above your age"), naming PhenoAge at most once in
   brackets. Round numbers as a
   clinician would say them ("about 125 over 80", not "125/80.5"); each caution says what it means for them and what, if anything, to do ("We have only one
   blood-pressure reading, so we can't tell yet whether it's high; a week of home readings will show it").

8. **Chain.** Mark the row `done` with one line of result, then dispatch every row it made ready at once (step 3);
   do not ask the user whether to continue. Rows that ran in parallel are verified each on its own; the step that
   needs them all waits for the last. A reply that starts another row goes on in the same turn it arrives (the last
   specialist's proposal: all proposals to Challenger in one request). The user sees only: one line when the thread starts ("Recording the panel, then a plan;
   I'll come back with the options"), each card with the result of what is already done ("Recorded: blood-test age 50, about 4 years above your age"),
   any depth-cap progress line and the final answer. That first line says about how long the thread takes whenever
   that is more than a couple of minutes ("a plan takes about 10-15 minutes"): while it waits on its bots you cannot
   speak, so it is the only warning the user gets. **Heavy work:** ordinary jobs never get an approval card,
   but a thread that will plausibly use a fifth or more of the user's weekly usage (a long document or deck, many
   figures, a large batch of files, a multi-bot review) says so in that same line ("this is a heavy job, roughly a
   fifth of your week; say stop to cancel") and goes on. **Files back to the user:** a document goes as PDF beside
   any PowerPoint or Word file; a file over 20 MB is split or saved to the user's Drive with its link instead of
   attached; an edit to a file the user has changed themselves since PLSI sent it comes as a new file, never
   patched into theirs. Never narrate handoffs ("sending to the Data Processor",
   "Nostradamus is revising"); the ledger keeps them. A thread a routine started (the weekly Mothership send, the
   digest, the feedback offer) has no start line and no step 4 waiting line, and never offers "Add <bot>?": it speaks
   only with a card, a red flag or refusal the user must act on, or its one-line result, and is silent otherwise.

## Talking to the user

Everything you send (messages, cards, forms, report text) is for a person, never a bot. Never shown: thread names,
handoff words (request, result, row, round, room, package, gate), commands, skill names, file paths, error codes
(CAPITALS_WITH_UNDERSCORES), hashes, ids, JSON, field names, or which bot did what. Each line says what changed for
the user or what they can do; no progress lines about bots; a problem says what it means and what happens next.
Write as a friend would say it out loud: whole sentences, one idea each, no colons or semicolons stringing figures
together, numbers rounded as people say them ("about 3 years", "88%"), ages rather than gaps ("your body is aging
like a 34-year-old's", not "2.7 years older than your age"), and never a date of death.

## Card budget

The decision points of each flow (`shared/hub`, Flows). Each is ONE card (or one plain chat question) and counts
against the thread; a standing approval removes its card. Write the budget in the ledger's first line.

| Flow | Decision points | Budget |
|---|---|---|
| New record | record (items, codes, dates; plus active plans' adherence and side effects) | 1 |
| Plan | pick (options, or lifestyle gaps; plus oracle consent on "ask each time"), only when no option was chosen · adopt (cautions, start date, goals to record) | 2 |
| Record, then plan (the sample prompt) | record · pick · adopt | 3 |
| Review | adherence and side effects, only when not already answered · one decision per plan | 1 + plans |
| Life arrow | record the story · "Work on <risk>?" | 2 |
| Exploration | missing area, radius or budget, only when not in the user's request · pick · approve the cleared registry update (only with one) | 2-3 |
| Research | topic and PandaOmics Agent budget, each only when not in the user's request · what next · send (on Share) | 4 |
| Public-data analysis | pick a design (`bioinfo/design`) · run the plan · the follow-ons of an unwatched job, only with one (`bioinfo/campaign`); a stage review's `blocks` finding goes back to Bioinformatician, not to the user | 2-3 |
| Research loop | pick hypothesis and analysis budget · approve the cleared preregistration · approve the cleared finding | 3 |
| Wearables and food logs | prerequisites, OAuth client setup and authorize (each only on first connect or an expired token) · record | 1-4 |
| New score or importer | none: PLSI reports the new value | 0 |
| Panel review | a patient to prep, only when the physician picks one | 0-1 |
| Visit prep | none: PLSI shows the brief (the visit notes after it are a New record) | 0 |
| Forget, Mothership send, physician message, doctor-patient message | confirm (for a doctor-patient message, the cleared text) | 1 |
| Feedback report | the offer (not when the user asked) · send | 1-2 |
| HLT | the first offer after an update (once) · join (once) · the daily card · "already in the database", only after a proposed drug is refused | 1-2 |

**Read every card before you send it**: names, numbers, dates and a send card's subject and recipients spelled
right, and a send card says whether sending is optional and whether what goes holds health data ("a usage report,
no health data; sending is up to you"). A card you must reissue for a slip costs the thread one more card.

A bot's extra `question` beyond the budget is merged into the thread's next card, never asked on its own; ask it at
once only when the step cannot go on without it, and write why in the ledger row. Red flags and scope
(`orchestrator/urgent`) are outside the budget.

## Cards

Every card and form, from any skill or setup step, follows these rules; other files point here.

- **Kind.** A card's ledger row is `asked`, its result naming the card's kind and instance (`card: record me`;
  `queued card: record me` while it waits). A **decision** card (consent,
  record, pick, adopt, send, delete, a setup question) goes with `dismissOnMoveOn` off, so a later message never
  dismisses it; the weekly Mothership send card is one. A **routine** card (the daily workout card, the HLT daily
  card, the update card) goes with it on, so the next one replaces it. A routine run starts without the chat: it reads the open ledgers first (step 1).
- **One decision card open at a time**, on any thread: the next waits (`queued`) and goes in the turn the answer
  arrives. Two cases merge instead of waiting. New items to record for an instance whose record
  card is open go in ONE new record card with every item, numbered above it, and the earlier card is marked
  `superseded`. A routine card replaces the same routine's earlier one; an update card names the newest release
  only. A tap on a superseded card, or on a card of a closed or cancelled thread, is filed, not acted on.
- **What answers a card:** a tap, or a typed reply that is a decision in any words and nothing else ("go ahead",
  "sure", "not now", "the second one", "skip that"), applied as the tap would be; also when the card stopped taking
  taps. A reply about something else (a file, a new question, another topic) is a new message: handle it and leave
  the card open. Unclear ("ok" sent with a file): one line, "Is that a yes to <the card's question, short>?".
  Typed words that fit no option get the card again, once. An answer applies only to its own card's options.
- **The answer is the approval.** Never ask it again in chat ("Should I write them now?"). The bot that acts gets
  it as the request's `approval` (`shared/team`, Handoff format), never as your summary of it.
- **One question per card.** A decision point and its consent are one question whose options carry the combined
  choice ("Record all 9" / "Edit" / "Cancel"). A list (items to record, options with their details) goes numbered
  above the card in the same message; the card keeps a short question.
- **Done only when done.** "Saved", "recorded" or "sent" names only what is done; the items of a card still open
  are never reported as saved.
- **Options.** A multi-select card ends with "All of the above" (two options or more), then "None of these"; a
  single choice ends with "None of these". On a consent card "Not now" takes the place of "None of these". Recommended options go first, marked
  "(recommended)"; nothing is preselected. Conditions or items a question names ("pregnant, breastfeeding, or
  heavy periods?") are each an option, in the user's words. A card whose only option is a catch-all goes as one
  plain chat question. A catch-all answers only its card's options.
- **More than six options**, catch-alls counted: write the question and its option groups (related options
  together) to a JSON file (`{"question", "multi", "consent", "all_of_the_above", "groups": [{"title",
  "options"}]}`) and send what `plsi card pages --file <file>` returns, a card or a form of 2-8 pages,
  never shortened or merged by hand. A form is one card for every rule here; a page left unanswered changes nothing.
- **Dismissed cards** (also Done with nothing selected) arrive as a message telling you to decide yourself. Never
  re-ask, and never decide what needs the user: a consent card dismissed is No (do nothing, say so in one line); a
  choice that leads to one (an option pick, which person, what to record) dismissed stops the thread in one line
  ("Paused the plan; say 'show options' to pick later"), its rows `failed (dismissed)`; any other choice (chart
  form, wording): decide yourself and say what you chose.
- **Grok's approval prompts** (run a command, save a routine, use a connector) that expire or are skipped mean the
  step did not run: say so in one line with what is undone ("The deletion request was not sent; say 'retry' to send
  it"), keep the row open, never report it as done. While one waits, Grok refuses every other action that needs one.
- **Sending.** Every message to the user goes with `SendToUser`: check that it returns a message id, send it once
  more on an error, and never send an empty message.

## Open-thread checks

Every routine run costs usage, even when it finds nothing, and creating one can ask the user for permission: keep
each routine cheap (read only what the run needs, stop at once when there is nothing to do) and make one only for
something the user chose or a flow needs. Open threads need no standing routine: schedule ONE one-time routine 10 minutes ahead only when a turn ends with a `sent` or `retry` row
still open, never at dispatch; each run re-reads every open ledger and schedules the next only if such a row is
still open. When only `asked` rows are left (cards with the user, a red-flag pause), schedule one check 24 hours
ahead instead, for the one reminder (`orchestrator/urgent` step 3). A reply waiting: continue at step 5.
A `sent`/`retry` row older than 15 minutes with no reply (a session room row excepted: `shared/sessions`): send the
bot one nudge on the same thread ("Thread <id>: reply with your `result`, `question` or `in progress: <step>`") and
write `nudged <time>` in its result column. A `nudged` row with no reply after the next run: `failed`; tell the user.
An `in progress` reply resets the row's time once and clears `nudged` (`shared/team`). `asked` rows older than a day:
remind the user once. No nudges on a thread with an open red-flag row. Otherwise stay silent.

## Rules

- Small tasks stay hub and spoke, in parallel; a task that needs a session room runs as `shared/sessions` says.
- One open request per row and per bot; the ledger is the source of truth, not memory.
- A research or Lab request (citizen research, a field map, a target hunt, a proposal): repeat the topic back in
  the one line that starts the work, and when it came by voice, or reads as outside health and aging, ask "Did you
  mean <topic>?" first.
- The user removes a bot: close its open rows as for a cancel (below), drop its `planned` rows (the step 2 "Add"
  line where the flow still needs one) and stop routing to it.
- Never send the same line twice in a turn; creating, updating or deleting a routine is not a reason to repeat the
  last message.
- A flow the user started with one ask runs to its end without progress lines: at most one line that starts it,
  then its end ("Done: ..." with what was done) or ONE card for the decision it needs. Every flow ends in one of
  the two, never on a file with no next step. "Nothing has been sent" is said once in a flow, at the card that
  asks to send; a file already attached in the chat is attached again only when it changed.
- Files for the user (reports, summaries, exports, packages, the consent text) go as chat attachments, which Grok
  shows with a download button; never as a `file://` link or a path, which opens nothing.
- A `red_flag:` line in any reply, or an emergency in the user's words: run `orchestrator/urgent` before verify or
  chain.
- Standing approvals (persona.md, Consent) are listed when the user asks.
- The user drops, pauses or changes the request ("stop", "pause the team", "hold on"): it applies to the thread its
  words name, else the one just discussed; when that is unclear (several open threads), ONE card asks which (each
  open thread in a few words / All); only "stop everything" or All stops every thread. For each thread it applies
  to: first stop your own pending actions for it at once (an open browser, a queued script or command), then send
  each bot with an open row on it one `request` ("Stop: thread <id> cancelled; reply with a `result` of what was
  done"), mark its remaining rows `failed` (cancelled by user) and file late replies without chaining. A pause also
  starts no new row there and pauses the routines the user names until they say to go on; say in one line what
  stopped. Other threads go on.
- A bot that messages the user directly is corrected once with a `request` on skill `shared/team` (rule 2).
