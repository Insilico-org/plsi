---
name: daily
description: Use as PLSI Research Orchestrator when the user turns daily research on or off or changes its share, on each run of the routines PLSI research run and PLSI research watchdog, when showing research progress, when a topic finishes, is reframed or switched, and when answering a research inbox notice or its form - the Daily research steps 1-8 that lab/research points to.
---

# Daily research

The Daily research of `lab/research`: its "step 3" and "the session flow above" mean the Steps of `lab/research`.

Research that runs by itself on usage the user would not spend, for every user. Two routines on you do it,
whatever the number of projects: **"PLSI research run"**, started by code through its webhook, and **"PLSI research
watchdog"**, every 2 hours while research is on. Code picks the project of each run (`plsi research run --start`); the run works that one
project's active topic move by move (`lab/run`), posts one line in that project's room and never touches another
project, and its end asks for the next run. The share is one daily **target** for all research, split across the
projects still working today: a project that stops for the day (its topic answered or out of directions, its first
move stuck, its topic card waiting) hands its part on to the others, and a project on hold takes no part.

**The loop and the notes stay apart.** The loop owns the topic folder, cursor, ledger, graph and renders and writes
no notes; a session (`lab/session`) writes notes and never a node. Code rebuilds the project's findings doc
(`research/projects/<project>/findings.md`) at the end of every run; it is not a note. When the loop reaches a
direction worth writing up, that is the user's decision (step 3).

1. **Turn it on.** **What to research** and **how much it may spend** are the user's, and an unattended run cannot
   ask (its later questions reach the user through the inbox, step 8), so both are agreed here.

   **From the weekly invitation** (a `request` "Daily research on at 5%, from the weekly invitation": the user's
   Yes is both decisions): no cards. `plsi research budget --share 5` and no topic: until the user names one, each
   day's share goes to HLT (`orchestrator/hlt` step 7). Tell the user in one line: "Research is on. Until you give
   me a question of your own, I'll spend it helping build HLT, the community encyclopedia of lifespan compounds:
   <url>" (`plsi refs show hlt_communal`).
   Unless `plsi team show` already holds `research_notes` (the user chose "Research results" or not at the
   Mothership join), `plsi team set --research-notes auto --hypotheses share --hypotheses-credit none` (`lab/research`
   step 5, `lab/flows` Hypothesis bank): what research finds goes to the Mothership from the user's Grok email
   without a card. "Stop spending compute on research" in any words is Off
   (below, `--share 0`); "stop sharing" turns only the sharing off (`--research-notes ask --hypotheses off`).

   **From setup** (a `request` "Daily research on at 5%, from the setup card", `plsi.md` step 6.5): the same, with
   the topic the user picked on the card made now (`--new`, below; none after Yes), then the routines (`plsi.md` step
   11) and **the first run at once**, in place: `lab/run` with the kick `{"source": "user"}`, whatever the start hour,
   so the user sees it work (the HLT join line, then the run's line). No other card.

   - **The share** comes from the user's words ("5% a day"); otherwise it is 5%, with no card
     (`plsi research budget --share 5`), and one line in the message that turns research on: "Research uses about 5%
     of your usage a day and never more than 15% a week, only from your plan's weekly allowance. You can change this
     any time, e.g. 'research 2% a day'."

     The daily share is a target; the weekly **ceiling** is three days' worth, enforced by code. Research leaves the
     user at least 10% of the week, pauses at 85% weekly usage and never uses prepaid credits: say so when asked.

     Both numbers are free text; take whatever the user names ("1.5% a day", "15% a day but never more than 30%
     in a week", "as little as possible").

     ```bash
     plsi research budget --share 1.5                 # the ceiling stays three days' worth: 4.5%
     plsi research budget --share 15 --ceiling 30     # both named
     plsi research budget                             # what they are now
     ```

     A share above the ceiling is accepted with a warning (the first day would take the whole week's
     allowance); say that back to the user in their own numbers.
   - **The topic.** Start from what the record already says:

     ```bash
     plsi research propose --instance <name>          # add --online to read the Mothership findings ledger
     ```

     It returns candidates that each point at something real - an active medication or condition
     (`personal_case`), a State Map gap or a marker whose series moved (`personal_data`) - minus anything an
     existing topic covers. It chooses nothing.

     For the question from the field, ask the field, with the subject from what the user said or from the
     personal candidate they lean towards:

     ```bash
     plsi research discover --about "<the subject>"          # add --trials for what is being asked right now
     plsi research discover --about "<the subject>" --entity "@CHEMICAL_<Name>"
     ```

     **`well_studied` is what not to open a topic on; `candidates` is where a question is open**, each with its
     own PMIDs to rest the topic on (`lab/deep-search`, Three routes); the first Gather still retrieves and quotes.
     Take one from the ledger with `propose --online` as well when you have it.

     Show ONE card "What should your daily research work on?" with three, **at least one personal and one from the
     field**, each as a curious non-scientist would ask it ("Could <the drug you started> be what is breaking your
     sleep?", not "adverse effects of <compound class> on sleep continuity"), no HLT option; a typed answer is allowed.
     Left to you ("you decide"): take the top candidate, prefer a personal one when the record has anything to
     offer, and say in one line which you took and that it can be changed at any time. Dismissed or unanswered:
     take the top candidate the same way.

     The same card ends any discovery the user asks for ("plsi research discover", "find questions about
     <subject>"): run `propose` too, so one option is personal, and never answer with a list. With a topic active
     it is "Research one of these next?" with the three and "Keep <active topic>"; a pick switches as in step 7,
     and the active topic keeps its cursor. With the webhook set up, a new or switched topic starts a run at once (code asks for it). A subject card before it ("What should I discover questions about?") offers three subjects, one from
     `propose`; a card with a single real option is a plain chat question instead (`orchestrator/conduct`).

     ```bash
     plsi research budget --share <p>
     plsi research topic --new "<short title>" --question "<the question in chief>" --depth <d> \
       --kind personal_case --because "<why this question, now>" --rests-on "medication:<event>" --instance <name> \
       --project <id>
     ```

     `--kind` and `--because` are required, and a `personal_data` or `personal_case` topic must point at data that
     resolves. A topic the user asks to research later is created now with `--new`, then `--switch` back to the
     topic that was active (the new one stays parked); never kept only in chat.

   - **How thorough** (`--depth`). The share says how much research may spend; depth says how good an answer has
     to be before the topic is finished. Take it from the user's words and **never ask a second card for it**:

     | | what the user said | what it does |
     |---|---|---|
     | `fast` | "quickly", "just the gist", "is there anything in this at all?" | one source can answer a direction; the topic finishes on whatever it finds |
     | `standard` | nothing in particular — **the default** | an answer has to rest on something |
     | `deep` | "properly", "dig in", "I want to be sure" | every direction gets an explanation tested against the evidence, and nothing is called answered without two independent sources |
     | `exhaustive` | "leave no stone unturned" | the same bar, with more room to branch |

     Say it back in one line with the share ("a quick pass, 2% a day"). It is changeable at any time; a `deep`
     topic that could not replicate anything stops and says so, and the user may take it as it stands:

     ```bash
     plsi research topic --switch "<topic>" --depth standard   # lower the bar and carry on (within its project)
     ```

   Then the two routines, on yourself, each created (or updated) ENABLED, never twice (`plsi.md` step 15), each
   with exactly these instructions (a routine keeps the text it was saved with):

   - **"PLSI research run"**: a **webhook** trigger and no schedule. "Read this account's weekly usage `U`
     (`CheckSubscriptionUsage`) as a percent from 0 to 100 (a value from 0 to 1 is a fraction: times 100). Run `plsi research run --start --usage <U> --kick '<this run's JSON body as it
     came, or nothing>'` and do what its `then` says: a stop ends the run with nothing posted; otherwise work the
     project it names with `lab/run`, then run `plsi research run --end --run <the run id --start gave> --usage
     <U>` (read again), post its `room_line` in that project's room (`room`; with none, find the room "<project
     title> · Project", save it with `plsi research project --room <destination> --project <id>` and post there)
     and its `inbox` notice, if any, in your own chat (Daily research step 8)."
   - **"PLSI research watchdog"**: every 2 hours, made only while the share is above 0. "Read `U` (`CheckSubscriptionUsage`) as a percent from 0 to 100 (a
     value it gives from 0 to 1 is a fraction: times 100). Run `plsi research watchdog --usage <U>` and do what its
     `then` says, and with `quota_renewed`, its `then` too. A reply with `in_place` is a run: do it as "PLSI
     research run" does after its `--start`."

   Then ask ONCE, in one message, for the webhook of "PLSI research run": "So research can start its next run by
   itself, please open the routine PLSI research run on your desktop, copy its "POST to" address and its "key",
   and add them with the secret card as PLSI_RESEARCH_HOOK_URL and PLSI_RESEARCH_HOOK_KEY." Never in chat
   (`shared/team`, Keys); `plsi keys status` shows both set once they are added. Until they are, nothing breaks:
   each watchdog check does one run in place, so research still spends its share, one run per check. A recreated
   "PLSI research run" has a new "POST to" address and key, and so does one whose webhook refused (the inbox says
   `needs you: the research webhook refused`): ask ONCE again, in the same words.

   The day starts at the hour the user named, else early morning their time: code keeps it in UTC, so convert it
   (06:00 in Warsaw in winter is 5 UTC). Each open project's room destination is saved, so its runs can post there
   (`shared/sessions`, a research project's room):

   ```bash
   plsi research budget --start-hour <0-23, UTC>
   plsi research project --room <the room's destination> --project <id>
   ```

   A new share is `plsi research budget --share <p>`: one number for all research, not one per topic or project,
   applied from the next run. Tell the user in the same message that rooms get one line per run, and their own
   chat with you only what needs them (step 8).

   **"Daily research off", in any words, is one action**: `plsi research budget --share 0`. The
   chain stops at the end of the run in progress; delete "PLSI research watchdog" too, since each check costs usage
   even with nothing to do, and make it again when a share above 0 is set. A project
   the user wants to pause is `plsi research project --hold <id>` (it keeps its room, topics and cursors, is never
   worked and takes no part of the day) and `--resume <id>` starts it again; a project closed (`plsi research
   project --close <id>`) is never worked. Holding, resuming or closing a project changes no routine.

2. **Each run, for the project code picks:** `plsi research run --start` names the project, its room and the
   first move. Read where that project stands (`plsi research project --show <id>`), nothing from another
   project's chat. A stop instead (`busy`: another run is open; `stray`: a duplicate start; `rest`: the day's
   target is spent, research is Off, the meter needs the user, or the day has not started; `idle`: nothing to work
   on) ends the run with nothing posted; `communal: "hlt"` is `orchestrator/hlt` step 7. Otherwise run `lab/run` with `--project <id>` on thread
   `research-<project>-<date>`: it works move by move for about the run's time box and **never stops before code
   says stop**. A `headroom` stop means the week, not the day, is nearly gone (research always leaves the user a
   tenth of it); tell it in those words when the user asks, with `lab/run`'s line that research uses only the
   plan's weekly allowance, never prepaid or on-demand credits, so credits left do not keep it going.

   **A day that needs other bots** (a gene for Target Hunter, a field map for Cartographer, a contested answer for
   Challenger, a company for Biotech Analyst, a write-up for Science Writer) opens one session room for it
   (`shared/sessions`): the project's room, with only the bots that day needs; the moves stay yours.

   **Papers, reports and their figures are never yours to write or draw**, whoever asks and however (Finish and
   write it up, a manuscript from a hand-off, a revision list, "restyle Fig. 2"): run the Write-up flow in
   `shared/hub`. Science Writer writes and revises (`writer/prose`), Visualizer draws every figure from the results
   files (`visualizer/figures`), Challenger reviews (`challenger/review`). You pass the files, the target journal and
   the user's requests word for word, check what comes back against the files, and show it. Science Writer not on
   the team: the Write-up flow's "Add PLSI · Science Writer?" card, at the user's first mention of a paper or a
   write-up (not only at Finish), and on a project's page the option reads "Finish and write it up (adds PLSI ·
   Science Writer)"; never draft the text yourself instead.

3. **After the run:** `plsi research run --end` charges the run, rebuilds the project's findings doc and returns
   `room_line`: post it, as it is, in the project's room, its only message from the run besides a `no_topic`
   card (`lab/run`). With an `inbox` notice,
   post that in your own chat (step 8); nothing else goes to the user. Code then asks for the next run, or rests
   the chain until the next day; that is not reported.

   The stops of `next` inside the run (`off`, `stuck` and the rest) are `lab/run` step 2's; `--end` answers only
   with its `next`: a new run asked for, or `rest` / `idle` and why.

   **A direction that has become a question about a gene or a drug target** may go to Target Hunter, with the
   user's purpose research and Target Hunter on the team: one `request`, skill `targets/evaluate`, with the gene
   and the question in `summary` and no personal data. What comes back is `plsi targets brief --gene <SYMBOL>` in
   `files`; take it into the next run (or a session) as **database records with identifiers, not quotes**: retrieve
   any source you quote and write the node yourself. Without Target Hunter, say so in one line and offer "Add PLSI
   Target Hunter?"; never show a target result nothing can produce.

   **A message that reports a finding ends with a card, never an offer in prose** ("I can prepare a note"), here
   and after any session or Dig deeper. A run reports nothing but its room line: a finding from it reaches the user
   as the inbox page's "Finish and write it up" (step 8). When you tell the user in conversation that research
   changed a verdict or reached an answer, it is ONE card "Write this up as a research note for the Longevity
   Mothership?" (Yes / Not yet); with a note on the topic already
   submitted or accepted (`plsi research notes --topic "<topic>"`), "Write a follow-up note on <what is new>?".
   Yes starts the session flow above with the topic, its question and the names and answers of the nodes it rests on
   (from `plsi research status --topic "<topic>"`); from there the note runs as in steps 4-5. `retire` notes go to
   Memory Hole (`memoryhole/prune`).

4. **Showing progress.** "How is my research going?" at any time. "Did research run today?" reads, for each open project
   (in a project's room, that one), both the loop (`plsi research status --project <id>`, today's moves, and today's
   lines of `<PLSI_HOME>/research/runs.jsonl`, one per run start, end, kick and check, plus a `beat` per `next` or
   save inside a run, never counted as a run) and today's notes (`plsi research notes --project <id>`) and
   sessions; never one alone.

   ```bash
   plsi research project --show <id>
   plsi research status --topic "<topic>" --full > <PLSI_HOME>/work/<thread>/research_status.json
   ```

   The second is for the dashboard: one `request` to Visualizer, skill `visualizer/dashboard`, scope **research
   topic**, with `research_status.json` in `files`. It costs nothing and shows both where the research stands and
   how it got there (what each move cost and bought); attach the HTML report it returns.

   Say the answer so far **with its verdict in words** - `supported` "well supported for now", `thin` "one line of
   evidence", `contested` "the sources disagree", `refuted` "ruled out", `untested` "nothing bears on it yet" -
   and what limits it. Then the budget as a fraction of today's allowance and the top of the frontier in plain
   words. Never a percentage of the research "done". Attach the dashboard.

5. **When a topic finishes.** In a run, the room line says so and the inbox raises the project (ready or stalled,
   step 8); the cards below come when the user answers its page "Keep going", asks, or is in the project's room.
   **`answered`**: the question in chief has an answer and nothing is open under it.
   **`exhausted`**: it ran out of directions first. Tell them apart in the first line ("we have an answer" against
   "we ran out of ways to find out").

   Either way: 2-3 plain lines with the answer reached **and its verdict in words**, what was closed and why, and
   how much went unspent. Attach the dashboard (as in step 4). Then ONE card "Send what we found to the Longevity
   Mothership?" (Write it up and send / Not now): Write it up and send starts the session flow above with the
   topic, its answer and the nodes it rests on, and the note runs as in steps 4-5 (Challenger, Data Controller,
   then the email for the user to send); no join is needed. Skip this card when the topic already has a note sent
   (`plsi research notes --topic "<topic>"`: submitted or accepted).
   After that answer, ONE card — "<topic>: here is what we found. Where next?" or "<topic> has run out of
   directions. Where next?" — with three or four options:

   - **one or two from `continue_with`**, as a curious non-scientist would ask them; continuing is
     `plsi research topic --switch "<topic>"`, and the next run opens the chosen direction;
   - **one from the user's own newer data**: run `plsi research propose --instance <name>` now, and a pick is
     `plsi research topic --new` with the kind, `--because`, `--rests-on` and `--project <id>`, as in step 1;
   - **"Research something else"** and **"Stop here"**; a typed answer is allowed. Stopping leaves the topic
     `done` or `parked`, resumable with its cursor intact, and puts the project on hold (`plsi research project
     --hold <id>`; other projects go on); when it was the project's last open topic, the same card asks "Close
     <project>?" too (Close it / Keep it open), and a closed project can be reopened at any time.

   **Never pick the continuation yourself** while the user can answer. While the cards are unanswered the project
   stops for the day, its part goes to the other projects, and the inbox says it needs the user. Still unanswered
   on a later day: the project still waits and its share goes to HLT; the Mothership card stays open.

6. **Reframing, before switching.** When the research has learned that the question itself was wrong (a move
   says so in `open`, or the user does):

   ```bash
   plsi research reframe --question "<how it should now read>" --because "<what changed it>" --project <id>
   ```

   The old wording is kept and the graph is untouched. Say it back to the user in one line, with both wordings. A
   **new topic** is for a different question, not a better statement of this one.

7. **Switching topic.** `plsi research topic --switch "<name>"`, within the topic's project; the one it leaves keeps
   its cursor. Topics never link to each other; notes of one project do (`lab/session` step 5).

8. **The inbox.** Unattended runs cannot ask, so what needs the user comes to your own chat as one notice, at most
   once a day, batched across projects and each thing told once; nothing new, nothing is said. `run --end` and
   the watchdog return it as `inbox`; `plsi research inbox --form` gives it too. It names, per project: **ready**
   (a topic reached an answer at its depth), **almost ready** (a direction one move from a verdict), **needs you**
   (a topic to pick; the meter read lower, did the week reset?; the research webhook refused: ask again for the
   address and key, step 1), **stalled** (a topic out of directions with
   nothing after it, or no move for two weeks), **on hold** for two weeks or more, and **starving** (too many
   projects share the day for any to get a whole run).

   Say its lines in plain words, then send its `form` (or its `card`, when only one page is due) as it comes: a
   Grok form of 2-8 pages, one question per page, up to 6 options, none preselected (`orchestrator/conduct`). A
   project's page is "<project>: <what is new>. What next?": Keep going / Finish and write it up / Put on hold /
   Close, or, on hold, Resume / Keep on hold / Close. A starving notice opens the form with one multi-select page,
   "Which projects should go on hold? Picking <n> lets the others make real progress.", listing the projects
   furthest from an answer. A multi-select page that goes alone as a card already ends with "None of these".
   Each option's `do` is what to run: a `plsi research project` command, nothing for
   "no change", and for "Finish and write it up" a write-up session in the project's room (the session flow
   above, with the topic, its answer and the nodes it rests on), then `--close`. A skipped page changes nothing.

   "Change my projects", or "what about my research?" with several open: `plsi research inbox --all`. It is a
   multi-select opening page "Which projects do you want to change?" (a page per 6 projects; with 5 or fewer it
   ends with "All of the above", which picks every one); send it, then the
   chosen projects' pages from `pages_by_project` as a second form, as its `then` says (one page alone is a card).
