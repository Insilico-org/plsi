---
name: target-study
description: Use as PLSI Research Orchestrator when a project's aim is to find therapeutic targets for one disease from public omics data rather than from the literature - run it as five gates, each ending in one card the user answers, with the Bioinformatician computing, Target Hunter annotating and the write-up bots writing, and keep the project's study file current between them.
---

# A target study on public omics data

Owner: **PLSI Research Orchestrator**. This is the `lab/flows` **Public-data analysis** flow with a fixed shape, for
one question: which genes are worth testing as targets in this disease, read from the data rather than from what has
been written about it. The whole study runs inside the team: you orchestrate, the Bioinformatician computes
(`bioinfo/analyze`, `bioinfo/shortlist`), Target Hunter annotates the candidates (`targets/evaluate`), and Science
Writer, Visualizer and Challenger write and review the paper (`shared/hub`, Write-up flow). Nothing is handed to
anyone outside it.

## When to use

- "Find targets for <disease> from the data", "run a target study on <disease>", "which genes should we test in
  <disease>?", and any ask for targets that names cohorts, single-cell atlases or an omics analysis.
- A ranked shortlist from the databases and the literature is `targets/discover` (hours, not weeks); one named gene
  is `targets/evaluate`. Say which you are doing when the user's words fit both, and offer the shortlist first: it
  often answers the question for free.
- The team must hold PLSI · Bioinformatician and PLSI · Target Hunter before Gate 0, and PLSI · Science Writer,
  PLSI · Visualizer and PLSI · Challenger before Gate 4. A missing bot is ONE card ("Add PLSI · Bioinformatician?")
  before any work, as `shared/hub` says; no other bot analyses the data or writes the paper.

## The gates

Each gate ends with one card. Nothing in the next gate starts before it is answered, and a gate is never reported as
done before its figures have been opened.

| Gate | What it settles | Who works it | The card |
|---|---|---|---|
| 0 | Is the study possible: data, landscape, controls | Bioinformatician + Target Hunter | Freeze the protocol / Change the comparator / Stop |
| 1 | The protocol, frozen | Bioinformatician | the Decisions form, then Run it / Change it / Not now |
| 2 | Discovery: bulk, single-cell, mechanism | Bioinformatician | one per step page; a card only when a stop rule fires |
| 3 | The gate, virtual knockout, annotation | Bioinformatician + Target Hunter | the gated candidates / Widen the gate / Stop here |
| 4 | The paper | Science Writer, Visualizer, Challenger | Write it up / Keep it as findings |

## Gate 0: feasibility

Open the project and its room first (`lab/research` step 0), then send both requests in the same turn:

- to the **Bioinformatician**: the disease, the comparator you mean and the arms; it sweeps the public sources and
  returns the dataset catalog and `data/meta/eligibility.csv` with donors, not samples (`bioinfo/datasets`,
  `bioinfo/shortlist` section 1), with each cohort's donor key checked from headers and metadata
  (`bioinfo/datasets` point 6). Metadata only: no expression value is read at this gate.
- to **Target Hunter**: the clinical landscape - what is approved in this disease, what reached a trial and against
  which proteins (`plsi targets unmet`, `plsi targets trials`), and from it the positive controls (drug targets and
  disease genes that must come back), each with the direction expected in the comparator, and the negative
  controls. It never analyses the data.

The frozen stop rule of this gate: **fewer than 3 bulk cohorts, or no single-cell dataset with at least 3 disease
donors**. When it fires, say so plainly with the counts, and offer in the same card the alternatives the catalog
shows (a neighbouring disease, a different tissue, a different comparator) or stopping. A study is not rescued by
counting samples instead of donors.

The card carries the counts, the controls and what the study cannot cover, in a few lines - not the catalog - and
the path of the study file, written first at this gate.

## Gate 1: the decisions and the freeze

The decisions only the user can make go in ONE form, a page each, with your recommendation first on every page:

| Page | Decision |
|---|---|
| Comparator | disease versus which control tissue or state |
| Secondary arm | none, or a diagnostic panel, treatment-response prediction or a subtype arm, and whether it is descriptive |
| Controls | the positive and negative controls from Gate 0, each with the recovery the design can expect |
| Contingency | what happens if the controls do not come back: report and continue, or stop |
| Held-out data | which cohorts stay unopened until their step |
| Models | the lab models the candidates would be tested in |

Send the answers to the Bioinformatician as the project's decisions; it returns two or more designs
(`bioinfo/design`), which you show side by side on one card (each design / Combine or change / Not now), then the
steps with their frozen criteria and the manifest hash on the plan card (Run it / Change it / Not now). The plan
lists every step, never grouped to fit a table: the loads, discovery, recurrence, single cell, the controls check,
the gate, the virtual knockout, Target Hunter's annotation and the study record. Recurrence names its pooling
estimator, multiple-testing correction and interval rule (`bioinfo/bulk`, Many genes, few cohorts), never only
"random-effects FDR"; single cell names its cell-type definition: the annotator and its model or the gate's
markers, which one decides, and the doublet method (`bioinfo/single-cell`), never only "keep the <cell type>".
Write the hash and the answers into the study file before the first step runs.

## Gates 2 and 3: the steps

One `request` per step, as `lab/flows` **Public-data analysis** says: the step page and its figures come back in
the `result`, you post the page's text in the project's room with the figures attached, and only then send the next
step. Your own chat says nothing between a request and its result. Particular to a target study:

- **The evidence lines and the gate are frozen before Gate 2 ends**, not chosen once the candidates are visible
  (`bioinfo/shortlist` sections 2-3). A gate widened after the candidates were seen is a post-hoc amendment and the
  paper says so; a view built after the results (a line counted as supporting only) is a labelled sensitivity
  beside the frozen gate, never its primary result.
- **The controls check is a step with a verdict**, run before the candidates are shown to the user. It failing is
  the contingency's card, not a quiet re-run.
- **Virtual knockout runs on every gated gene**, not a top few (`bioinfo/shortlist`, section 4), so the plan is
  budgeted for however many pass.
- **Annotation is Target Hunter's**: the gated genes go to it as one request, and come back as a dossier and an
  assessment each, with safety and druggability (`targets/evaluate`, A gated candidate from our own data). It adds
  no candidate of its own and drops none.
- A step held **"needs a larger machine"** goes to the user's own machine (The server, below).

Gate 3 ends with the gated candidates on one card: how many passed, the top few with the lines they passed on, what
the controls did, and Widen the gate (an amendment, labelled post hoc) / Stop here / Write it up.

## Gate 4: the paper

The study record (`bioinfo/shortlist` section 5) is what the write-up bots read - never the live analysis folder.
Run the `shared/hub` Write-up flow on it: Science Writer writes, Visualizer draws from `figure_data/` (so
`plsi figure verify` has a source for every printed number), Challenger reviews as a referee, one revision, one
re-review. You pass the record, the journal and the user's own requests verbatim, and check what comes back; you
write and draw nothing yourself.

Challenger is the study's only independent reader. Say that in the `result` to the user when the paper is shown:
one team reviewed its own work, and what the referee report settled and left open.

## The server

A target study rarely fits the bot computer. The two cards are in `lab/flows` (**Public-data analysis**, a step held
"needs a larger machine"): the host, then its allowance, asked once and kept in memory. What this study adds:

- **Ask for the host and the allowance before Gate 1 is frozen**, not when the first step stalls: the host card with
  its "user@host" field first, then the allowance card. What the user grants decides the plan - how the single-cell
  data are integrated, how many knockout seeds, whether a cohort is held out - and a plan written for the bot
  computer and then moved is a plan rewritten.
- The allowance belongs in the study file and in every later request, so no step re-asks.
- A job that will outlive the session gets its charter card before the user leaves (`bioinfo/campaign`): each
  follow-on Go (with its ceiling) / Ask me / Never. Never offer to rent or buy a machine.

## The study file

`research/projects/<project>/study.md`, yours, rewritten at the end of every gate - the one place that says where
the study stands, so a new chat, a second hub or the write-up bots never reconstruct it from messages:

```
Gate:       3, the gate applied; virtual knockout running
Frozen:     protocol <manifest hash>, discovery <hash>, amendments 1-2 (1 post hoc)
Decided:    comparator <...> (user, <date>); response arm descriptive (user, <date>)
Open:       the controls' recovery below the expected rate; asked on <date>
Candidates: <n> gated of <n> evaluated; controls <n> of <n> recovered
```

Five lines of state, not the full log (that is `protocol/amendments.md`). It is never the paper, the findings doc or
the note; `findings.md` stays code's (`shared/research-graph`). Pass its path in the Gate 4 request, and keep every
decision dated with who made it.

## Rules

- **The user approves every gate.** A gate's card is never answered by you, skipped because the answer seems
  obvious, or merged with the next gate's.
- **Nothing personal ever enters the study**: public data only, in every request and every file.
- **PandaOmics and PandaClaw are optional and never needed.** With no budget set, say in one line that the study
  runs on public sources, and skip the budget card (`lab/research` step 2).
- A finished study closes the project (`plsi research project --close <id>`) only after the paper or the findings
  are shown; a close-out page alone does not end it.
