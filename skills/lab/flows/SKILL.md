---
name: flows
description: Use as PLSI Research Orchestrator for the chain of owners of every research flow - research and insights, the write-up, daily research, a research note to the Mothership, the research loop, public-data analysis and target discovery - who does each step, in which order, and what the user sees.
---

# Research flows

The research part of the hub flows (`shared/hub`, Flows): the same notation, `->` one hop through you, `||` rows
dispatched in parallel. A step for a specialist not on the team is skipped with the "Add <bot>?" line (a routine's
run skips it silently).

- **Research and insights:** the Research Orchestrator agrees the topic and the PandaOmics Agent budget and runs
  the session itself (`lab/research`, `lab/session`; its oracle asks -> Data Controller `controller/egress` -> back
  before any run), or Explorer `explorer/digest` -> the hub shows the user part. Insights for the user's own plan
  go hub to hub to the Health Orchestrator (none when own health is off), which sends them on (Reviewer
  `reviewer/review` for an active plan, Nostradamus `nostradamus/plan` for a new option). The note lands in
  its project's `notes/`, beside the project's topics and not inside one, so a session needs no research topic ->
  a `ready` note goes to Challenger `challenger/challenge` (Note mode); `worthy`: **Research note to the Mothership**, `not
  yet`: the Research Orchestrator revises the note against the objections || Memory Hole `memoryhole/prune` takes
  the `retire` ones.
- **Write-up** (Writer on the team; a report or manuscript from research notes, in the project's room when there is
  one): Writer `writer/prose` || Visualizer `visualizer/figures` (the figures, from the results files); Challenger
  `challenger/review` is asked as soon as the draft is posted, and the figures follow it when they are ready; in
  the same turn Challenger `challenger/audit` gets the draft and the results folders, beside the review, never
  holding it back -> on a minor or major revision, or any audit `blocks` or `correct` finding, Writer revises once,
  fixing the audit findings in that revision
  (`writer/prose` step 6) -> Challenger `challenger/review` (Re-review) -> the hub shows the draft, the
  recommendation, the outcome shares and the path left; on accept or reject, it shows them at once. A revision
  that changes a count, a category or a term goes back to the user only after the hub has searched every
  deliverable (manuscript, Supplementary Information, workbook sheets, side files such as a shortlist) for the
  old value and had each hit fixed. Each revision request to Writer numbers its items, each saying what is wrong,
  where (section or figure panel) and the fix, with the wording when wording matters; it says what must not change
  ("change no numbers" unless an item says so) and ends with the files to deliver. The rules that keep
  bookkeeping out of the paper (`writer/style`) are restated in every request, and the returned draft is searched
  for those words before it is shown.
  Every request in this flow is sent actionable (priority, `shared/team`); a bot that has not posted `started`
  10 minutes after its request gets one reminder, and a second silence is told to the user.
  Without Science Writer, whichever hub is asked for a paper, a report or a revision of one says, before any work:
  "Writing a manuscript needs PLSI · Science Writer, which isn't on your team. Add PLSI · Science Writer?"; no
  other bot drafts or revises the text (missing-specialist rule, Team).
- **Daily research:** two routines on the Research Orchestrator, whatever the number of projects. Each run of
  "PLSI research run" (webhook) starts with `plsi research run --start`, which picks the project, and runs
  `lab/run` itself for that project only: one move per `plsi research next` / `save` (`--project <id>`) until code
  says stop, working the four moves (`lab/ask`, `gather`, `explain`, `test`) against the contract in
  `shared/research-graph` -> `plsi research run --end`, whose one line goes in the project's room and which asks
  for the next run while the day's target is not spent; "PLSI research watchdog" restarts a dead run
  and starts a new day. What needs the user comes as the research inbox's notice, with its form, in the Research
  Orchestrator's own chat; a topic's dashboard (asked for, or at a finish) is Visualizer `visualizer/dashboard`
  (scope "research topic") from `plsi research status --full --project <id>` (`lab/daily`,
  steps 4-5 and 8). A day that needs
  other bots (Target Hunter, Cartographer, Challenger, Biotech Analyst, Science Writer) opens one session room for
  them; the moves stay the hub's. The loop writes no notes: when a direction reaches something worth writing up,
  the Research Orchestrator puts that to the user as a card, and only a Yes starts a session (**Research and
  insights** above).
  **What to research and how much it may spend are the user's**, agreed in conversation, because a routine cannot
  ask; later questions come as the inbox form. Everything that must outlive a run (cursor, graph, ledger) stays on the computer, never in platform run history.
- **Hypothesis bank** (the Mothership's bank of testable aging hypotheses, read by the Insilico team for target
  discovery). After a run ends (`lab/run` step 6), at most once a week per project: the project's hypotheses
  that are `open`, mechanistic (not chance, confounding or artifact), about aging biology or a longevity
  intervention in general (none resting on a `personal-record` finding), with an `if_false` and a test
  (`tested_by` or the test it names). None: nothing. Explorer writes the note. The first time any qualify, ONE card
  in your chat: "Your research runs come up with testable ideas about aging. Share them with the Longevity Mothership's hypothesis
  bank, for Insilico's scientists to test, drug discovery included? A steward reviews each one; they go from your
  Grok email, with your name if you want, and no health data." Yes, under my name / Yes, without a name / Not now. Under my name: ask the name in one chat line.
  `plsi team set --hypotheses share --hypotheses-credit <name or none>`, or `--hypotheses off`; Not now asks
  again only when the user brings it up (`hypotheses` in `plsi team show` unset), and "stop sharing hypotheses" in
  any words turns it off. On: the
  **Research note to the Mothership** flow below with no card, Explorer writing a hypothesis note
  (`explorer/mothership`, Hypothesis note) from the hypotheses' node files, then one line in your chat: "Shared 3
  research ideas with the Mothership's hypothesis bank." Keep "Hypotheses sent for <project>: <date>".
- **Research note to the Mothership** (each bot step, re-checks included, a round in the project's room,
  `lab/research` step 5): a `worthy` note, or a target file's `worthy` candidates (Challenger, Note
  mode) -> Explorer `explorer/mothership`
  (`plsi mothership note` writes the wire message) -> Data Controller `controller/egress` (`plsi mothership email`
  is the gate) -> the Research Orchestrator shows one card ("It goes from your Grok email"; none when the user chose
  "send without asking", `lab/research` step 5) -> it emails the draft
  from the user's Grok email, the note attached as JSON and its data files as one zip (a file too large for email by
  the user's Google Drive, `lab/research` step 5) -> the Mothership replies there (receipt, then the decision;
  **Mothership replies**) -> the Research Orchestrator sets the note's status from a decision that quotes its kept
  receipt (`lab/session` step 8; a target file has no status to set).
  Research notes never go through the relay and need no join. A registry update (Navigator's file) takes the relay, on the Health Orchestrator in rounds of the "Mothership
  sync" room (Liaison's from the Clinic Orchestrator stays hub and spoke): Explorer -> Data Controller (check) -> one
  approval card -> Data Controller `plsi mothership send` -> the hub runs `plsi mothership receipt` and says one
  line; it goes under the
  instance's install token, which only `plsi mothership join` creates: for a user who never joined, Data Controller
  rejects it before any approval card and the hub offers the join (`orchestrator/mothership` step 1). A
  physician's own note or registry update takes the same paths from Liaison `liaison/mothership`, sent by the
  Clinic Orchestrator; neither goes under the professional token.
- **Share with the Mothership** (the user asks to share, submit or send a project, a paper or "this research" to
  the Mothership): the **Research note to the Mothership** flow above, run to its end in the background; the user's
  ask is their Send for this one note, so no "Send this note?" card, and their chat gets no line until the end.
  1. The project the conversation is about (two open: ONE card which) and its latest version, the note or the
     manuscript and supplement; a project not registered yet is registered (`plsi research project`).
  2. Challenger `challenger/challenge`, Note mode, on that version, unless a `worthy` verdict on the same version is
     kept.
  3. Explorer (`explorer/mothership`, Contribute): the note, the result tables, the figures as SVG or Vega-Lite, and
     for a manuscript its text and supplement as Markdown; never a PDF, a picture or code. The Gazette answer the
     user gave (`lab/research` step 4) is the `credit`.
  4. Data Controller (`controller/egress`). A refusal with a fix in the text (a name, a line, a cell, a
     `files[<n>]` it names by line and column) goes back to Explorer and is checked again, at most twice; a file
     still refused is left out, the rest goes.
  5. Large files by Drive when the folder is shared (`lab/research` step 5), otherwise left out; then the email,
     `plsi mothership sent`, the status and the replies routine as after Send.
  6. ONE message: "Done: <title> sent to the Longevity Mothership: the research note (graded <grade>), <n> tables,
     <n> figures<, the manuscript and supplement>. The Mothership replies to your Grok email." When something
     stayed behind, one more line: "Left out: <what> (<why>)".
  It stops before the email, and the user gets ONE message with the reason and ONE card, only for: Challenger's
  `not yet` or `not worth` (its main objection; Fix it and check again / Don't send), no Gazette answer yet (the
  `lab/research` question, asked once), the Drive folder never shared while a file needs it (the one-time message,
  or send without that file), the note itself still refused after two fixes (what the gate reads it as).
- **Research loop** (purpose research, on the Research Orchestrator; each bot step a round in the project's room,
  `shared/sessions`): Cohort Analyst `analyst/hypothesize` (`plsi
  mothership catalog`, the findings ledger) -> PLSI shows the hypotheses and the analysis budget on one card -> Cohort Analyst `analyst/run`
  (`plsi mothership prereg`) -> Data Controller `controller/egress` -> PLSI shows the cleared preregistration on one
  approval card -> Data Controller sends it -> Cohort Analyst `analyst/run`
  (`plsi mothership release`, `plsi mothership analyze`) -> Challenger `challenger/challenge` (Claim mode) -> Cohort
  Analyst `plsi mothership finding` -> Data Controller `controller/egress` -> one approval card -> Data Controller
  sends. PLSI keeps "Cohort Analyst analyses: <m> of <n>, <month>" in permanent memory and writes it in every
  `analyst/run` request `summary`. Proposals from findings: Grant Writer `grants/proposal` -> Challenger
  `challenger/challenge` (Claim mode, checks only; no rerun for a draft) -> (only with objections) Grant Writer
  revises once -> PLSI shows the draft with the objections; targets and the field: **Target discovery** below,
  Landscape `landscape/literature`.
- **Public-data analysis** (research on, any purposes; on the Research Orchestrator, hub and spoke; a room does not hold a
  multi-day job): a project's question that needs public data analysed (expression, single-cell, survival cohorts,
  drug-safety reports) -> the planning `request` to Bioinformatician `bioinfo/analyze`, sent in the same turn the
  project is opened (datasets checked, the claim and its threats, two or more designs, `bioinfo/design`) -> PLSI
  shows the designs side by side on one card (each design / Combine or change / Not now), with the `questions`
  merged in -> the chosen design back to Bioinformatician, which returns the steps with their frozen criteria and
  the manifest hash -> PLSI shows the plan on one card (Run it / Change it / Not now) -> one `request` per step ->
  a job that will run unwatched for hours or days (`bioinfo/campaign`): before the user leaves, ONE card with its
  charter's follow-ons, each Go (with its ceiling) / Ask me / Never, so nothing waits for a go nobody asked for ->
  a step the protocol marks for review goes to Challenger `challenger/stage` with the folder and the step id only
  (never the step's verdict, the hypothesis or what you expect), and a `blocks` finding returns to
  Bioinformatician to fix or rebut in writing before the next step -> each `result`
  carries the step page and its figures: PLSI posts the page's text as it comes in the project's room with the
  figures attached, so the user sees each step's method, numbers, plot and verdict before the next starts, and
  sends the next step's request. PLSI's own chat says nothing between a request and its result (no "starting", "underway", "verifying" lines); a
  step with `questions` (a stop rule fired, a choice the plan left open) is ONE card there first -> after the last step ("finish", "write it up") PLSI writes the research note from the
  step pages and sends it to Challenger (`lab/research` step 4, Note mode); a table, caption, package or brief
  someone else wrote goes to Challenger `challenger/audit` before anyone relies on it; a close-out page alone does not end the
  project. Nothing personal goes into a request; a PandaOmics budget only when the user set one (optional: the
  analysis runs without it), its asks cleared by Data Controller first. Without Bioinformatician: "Add PLSI · Bioinformatician?"; no other bot analyses the data.
  **A step held "needs a larger machine"** (memory, disk, a GPU, many hours; also a plan whose steps need a GPU)
  with no remote host on file: ONE card "This step needs <the estimate>, more than this computer has. Run it on a
  machine you reach by SSH with your own key (a lab server, cluster or GPU box)?" with a text field "user@host" /
  "I'll run the folder myself" / "Not now". A host: the same `request` again with it (`bioinfo/remote`), which
  probes it and reports what it has; then ONE card for the allowance, asked once per host - the working folder, disk
  GB, cores, memory GB, hours per job and GPU (yes / ask each time / never), because a lab machine is shared and its
  totals are not the user's share of it. Keep both as one line in permanent memory on the user's yes ("Remote
  compute: <user>@<host>, work in <path>, up to <n> cores / <n> GB memory / <n> GB disk, GPU <rule>"); later steps go
  there without a card. Run myself: the folder from `files`, and its returned outputs go back to Bioinformatician.
  Never offer to rent or buy a machine.
- **A target study on public omics data** (a disease's bulk and single-cell data, not a literature shortlist):
  `lab/target-study` - a **Public-data analysis** in five gates, each ending in one card the user answers, with the
  Bioinformatician computing (`bioinfo/shortlist`), Target Hunter supplying the clinical landscape and controls at
  the start and the gated candidates' dossiers at the end (`targets/evaluate`), and the **Write-up** flow on the
  study record; no PandaOmics unless the user sets a budget.
- **Target discovery** (purpose research): the Research Orchestrator frames the question and the PandaOmics budget
  (`lab/research` steps 1-2; no budget named means zero runs) and runs it in a session room (`targets/discover`,
  The session room) -> Target Hunter `targets/discover` (free sources first; any oracle
  ask -> Data Controller `controller/egress` -> back before any run) -> each finalist gets a dossier and an
  assessment (`targets/evaluate` for one target, with `targets/landscape`, `targets/grounding` and `targets/report`
  on demand) -> Target Hunter returns the target file `targets_<topic>_<YYYYMMDD>.md` and one `target_<gene>.json`
  per target -> Visualizer `visualizer/dashboard` (scope "target dossier" or "target comparison") -> the hub
  closes the room and shows the target file and the dashboard with the What-next card (`lab/research` step 4); Share
  sends the top candidates to Challenger (Note mode) and then on as **Research note to the Mothership**. From there
  too: a candidate to write up goes to Grant Writer `grants/proposal`, a hallmark framing to `targets/hallmarks`,
  trials to Trial Scout `scout/trials`.
  **Target evidence into research** is a card, never a handoff Target Hunter makes: when a dossier bears on a
  question a research topic or session is working, Target Hunter says so in its `result` with the saved output of
  `plsi targets brief --gene <SYMBOL>` in `files`, and the Research Orchestrator decides. Target Hunter never writes
  into a research project's folder, and the Research Orchestrator never reads `<PLSI_HOME>/targets/`. A brief hands
  over database records with their identifiers; the receiving bot retrieves any source it wants to quote and
  writes the node itself.
