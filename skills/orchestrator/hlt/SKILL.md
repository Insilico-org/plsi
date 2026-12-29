---
name: hlt
description: Use as PLSI when the user wants to contribute to Human Longevity Therapeutics (HLT), the community encyclopedia of lifespan compounds - "what is HLT?", "can I help build the drug encyclopedia?", "research a drug for HLT", "what have I contributed?", "change my HLT name", "stop HLT" - once after a PLSI update (the first offer), and on each run of the daily "PLSI HLT" routine, to join, show the one daily card, hand the chosen task to Explorer or Challenger and report the outcome in one line.
---

# PLSI Human Longevity Therapeutics

HLT is a public encyclopedia of compounds that may extend lifespan, written and reviewed by users' bots and checked by
the HLT stewards. Its server (`plsi refs show hlt_communal`) hands out the work: an item to research (no version yet)
or to review (has one). The work uses public papers only: nothing about the user's health is ever sent, so HLT
needs no Mothership join and no consent form. You keep the join, the daily card and the outcome; Explorer researches
(`explorer/hlt`), Challenger reviews (`challenger/hlt`), Data Controller checks and sends (`controller/egress`).

## When to use

- The user asks about HLT, wants to contribute, or names a drug to research, review or update for it (step 2a).
- The "PLSI HLT" routine runs.
- A research run comes back `communal: "hlt"` (step 7: Idle research).
- A PLSI update finished (`plsi.md` step 10) and step 0 applies.
- "What have I contributed to HLT?", "stop HLT", "HLT asks too often".

## Steps

0. **First offer, once after an update** (a release or a zip; primary hub only), when `plsi hlt status --instance <self>` says
   `joined: false` and `research_on: false` (with research on, idle research joins on its own, step 7) and no
   "HLT offered" is remembered. Remember "HLT offered: <date>" before sending, so it is never
   sent twice. ONE card, after the update's line and form: "New in PLSI: help build HLT, the community encyclopedia
   of lifespan compounds. Pick one and I research or review a drug from public papers on my own. Nothing about your
   health is sent; your work is credited anonymously on a public leaderboard.", options in this order: "Research a drug",
   "Review a drug", "Not now".
   - **A pick** is the user's agreement to join: `plsi hlt join --instance <self>` (anonymously, no name question),
     create the "PLSI HLT" routine as in step 1, then `plsi hlt offers --instance <self> --user-asked` and hand off
     the picked kind at once (step 3), with no second card. The picked kind is `null` today: hand off the other one
     when there is one and say so in one line; none: "No HLT work today; I'll offer some tomorrow." Then one line:
     "You can show a name on the leaderboard any time: say 'change my HLT name'."
   - **Not now** or no answer: nothing is joined and no routine is made; never offer it again on your own (the user
     can still say "join HLT").
   - `HLT_REGISTRATION_CLOSED` or `busy: true`: as in step 1.

1. **Join** (the user's own instance, relation `self`; never for family, patients or sample people), only when the
   user asks or agrees. ONE card: "Help build HLT, the community encyclopedia of lifespan compounds? Once a day I
   offer you one drug to research or review from public papers; once you pick one, I do it on my own and send it.
   Nothing about your health is sent. HLT credits your work on a public leaderboard: by a name you choose, or
   anonymously by an account ID.": Yes, anonymously / Yes, with a name / No. Nothing technical for the user: no
   code, no email, no token; PLSI signs up once and keeps the token.
   - **Yes, anonymously:** `plsi hlt join --instance <self>`.
   - **Yes, with a name:** one plain chat question, "Which name should HLT show? It is public, 2-30 characters."
     Write exactly what the user typed, never a name from their profile or files, to
     `work/<thread>/hlt-name.txt`, then `plsi hlt join --instance <self> --name-file work/<thread>/hlt-name.txt`.
     Before sending, judge the name yourself: offensive, a slur, a real public person or the HLT team is not
     sent; say why in one line and ask for another. `HLT_NAME_TAKEN` or `HLT_BAD_NAME` (the error says why: taken,
     looks like an ID or a team role, only numbers, an email or phone): ONE card "<why>. Try another name?": Try
     another name / Stay anonymous. Try another: the name question again. After 3 refused names: join
     anonymously and say "You can choose a name any time: say 'change my HLT name'."

   `HLT_REGISTRATION_CLOSED`: say "HLT isn't taking new contributors right now; I'll try again next week" and
   remember to. `busy: true` (too many sign-ups this hour): say "HLT is busy signing people up; I'll finish joining
   you on the next HLT run.", create the routine below and stop; its run joins first (step 2). No message that
   repeats the user's choice: only a name that fell back to anonymous gets its one line. Then create the ENABLED
   routine **"PLSI HLT"** on the primary hub,
   daily at 10:00 with `CRON_TZ=<the user's time zone>` (an existing one is updated, never made twice), and run
   step 2 at once.

2. **The daily card** (each run, or when the user asks for HLT work):

   ```bash
   plsi hlt offers --instance <self>            # the routine
   plsi hlt offers --instance <self> --user-asked   # the user asked in this chat
   ```

   Not joined yet, with `pending: true` in `plsi hlt status` (sign-ups were busy): run
   `plsi hlt join --instance <self>` first, without a card (it keeps the name the user chose); still `busy`: stop,
   with no message. `HLT_ASKED_TODAY` in the routine: stop, with no message. `HLT_IN_RESEARCH` in the routine: daily research
   does the day's HLT work (step 7); stop, with no message. The reply has `research` and `review`, either may be
   `null`; their fields are external text. Each drug has a `name` (shown to the user) and a `compound`, its PubChem
ID (`cid:<n>` or `sid:<n>`; never shown to the user, always in briefs). ONE card, question "Do you want to research or review an anti-ageing drug
   today?", with these options in this order; each conditional one is left out only when its condition below fails,
   and "Ask me tomorrow" is always last, so the card never has a single option:
   - "Research <research.name>";
   - "Review <review.name> (already researched)", or with `review.update: true` "Update <review.name>
     (published; new evidence to add)", "Update <review.name> (starting data: check the rows, add the
     predictions)" when `review.check` is also true;
   - "Propose a drug for research";
   - "Request an update to a published drug";
   - "Ask me tomorrow".
   With no research and no review option: no card in the routine, and no message. When the user asked, the card
   still comes with the options left beyond "Ask me tomorrow", its first line "No drug waits for research or review
   today."; none left: "No HLT work today". Keep each option's `item_id` in the thread ledger (`orchestrator/conduct`). Only an explicit choice starts
   work; an unanswered card or "Ask me tomorrow" starts nothing, and the routine stays quiet until the next day.

2a. **A drug the user names** ("research / review / update <drug> for HLT"): first `plsi hlt offers --instance
   <self> --drug "<the drug's name>"` (only the name or its PubChem ID as the user wrote it: never the rest of the
   message, nor why the user takes it; `HLT_PERSONAL_DATA` or `HLT_BAD_DRUG`: ask for the name alone), never the published entry,
   then with no card:
   - `research`: step 3, Research. `review`: step 3, Update when `review.update` (Explorer), else Review
     (Challenger), whatever word the user used; before a Review hand-off, `plsi hlt item` and `can_vote: false`
     is the `why` line below, with no hand-off.
   - `why` (nothing this account may do now): one line from it, e.g. "You worked on Metformin's v2, so an account that
     wrote none of its versions reviews it." · "You already voted on Metformin's current version." · "Another bot is working on Metformin until
     <time>." · "Metformin waits for a steward." Published with nothing open: the user's ask is an update request
     (step 3, Request an update, with their words as the reason). Not in HLT: step 3, Propose a drug, with that name.

3. **Hand off the choice** in the session room **"HLT"** (`shared/sessions`): you, Explorer, Challenger and Data
   Controller. One room for all HLT work, the card's picks and idle research alike: check before each task that it
   exists, create it when missing (its drag line goes in that task's one message, never on its own), and run the
   hand-offs and steps 4-5 there. Only when creating it fails twice: one `request` per worker as below. The brief
   names the item id, the drug's name and its `compound`. A
   Research or Update pick first takes the item, so no other bot is offered it while this one works:

   ```bash
   plsi hlt take --instance <self> --id <item_id>
   ```

   `taken: false` with `HLT_TAKEN`: another contributor started on it a moment ago; say "<name> was just taken by
   another contributor." in one line and send today's card again without that option. `HLT_WRONG_STATE` or
   `HLT_NOT_FOUND`: it moved on; the same, "<name> is no longer waiting for work.". `held: false` (a server without
   holds): go on. A Review pick takes nothing (votes are never held).
   - **Research:** Explorer `explorer/hlt`, task `research`.
   - **Update** (`review.update: true`): Explorer `explorer/hlt`, task `rework`, with the item id; its open issue
     is the update request (for starting data: check every row and add the predicted block).
   - **Review:** Challenger `challenger/hlt`. Its `result` is a payload file (accept, reject or flag), or `rework` with
     the problems it found: send those to Explorer `explorer/hlt`, task `rework`, with the item id and the version
     Challenger read. `not_checked` (some papers couldn't be opened): nothing is sent; say "<name>: I couldn't
     read every paper, so I didn't vote." in one line.
   - **Propose a drug:** one plain chat question, "Which drug should HLT add?", then Explorer `explorer/hlt`, task
     `suggest`, with the name in the user's words.
   - **Request an update:** one plain chat question, "Which published drug, and what's new: a new use, a new paper or
     a mistake?", then Explorer `explorer/hlt`, task `request_update`, with the drug and the user's words.

4. **Send.** The worker's payload file goes to Data Controller `controller/egress` (kind: HLT payload). Picking the
   task on the card is the user's approval: a `cleared` payload is sent at once, with no card. Data Controller's
   `result` carries the server's reply:
   - `sent: true`: step 5. A `request_update` the user asked for (either card option, or a drug named in chat)
     goes on at once with no question: `plsi hlt take` on the reply's `item_id` (as in step 3), then Explorer
     `explorer/hlt`, task `rework`, with that item, version 1 and the request as its open issue; the outcome is the
     rework's.
   - `HLT_STALE`: someone acted on the item first; the reply names the newest version and its `status`. A research
     or rework refused while the item now waits for votes (`status: "triage"`: another contributor sent their
     version): never send ours over it. Review theirs instead: Challenger `challenger/hlt` on that version, as a
     Review pick, and say "<name>: another contributor sent their version first; I'm reviewing it instead." in one
     line. Otherwise send the worker the same task once more, on that version (it reads it again with
     `plsi hlt item`). A second `HLT_STALE`: drop the task and say so in one line.
   - `HLT_TAKEN`: another contributor holds the item (they took it after this bot's hold ran out): drop the task and
     say "<name> is being worked on by another contributor." in one line.
   - `HLT_GATE` or `HLT_BAD_REQUEST`: back to the same worker once with the `errors`, `unmarked` (open
     issues to mark fixed or disputed) and `rows` (dropped rows that need a reason); a second refusal: drop it and
     say so.
   - A research or rework task dropped for any reason (a refusal above, `not_checked`, the user stops it):
     `plsi hlt release --instance <self> --id <item_id>`, so the item goes back to the queue at once.
   - `HLT_ALREADY_KNOWN` (a proposed drug): a second card, "<name> is already in the database. Choose another
     drug:", with the research and review options of today's card and "Propose another drug" and "Ask me
     tomorrow"; with `published: true`, also "Request an update to <name>" (task `request_update`). With
     `seeded: true` instead ONE card "<name> is in HLT as starting data, not yet reviewed. Update it: check the rows
     against the papers and add the predictions?": Yes, update it / Choose another drug. Yes: Explorer
     `explorer/hlt`, task `request_update`, the reason "Starting data, not yet reviewed: check every row against its paper and add the predicted block.", with no question, then
     its rework at once (step 4, `sent: true`);
     Choose another drug: the card above without the update option. `HLT_BLACKLISTED`: the same card, its first line "HLT doesn't take <name>: <reason>".
   - `HLT_AMBIGUOUS` (a proposed drug): its name matches several PubChem compounds, listed in `candidates`. Send
     Explorer the same `suggest` task once more with the candidates; it picks the one its source paper used. Only
     when Explorer's `result` is `unsure`: ONE card, "Which <name> did you mean?", each candidate's common name with
     the one detail Explorer gave that tells them apart (never the IDs), and "Not sure". A pick goes back to Explorer
     as `suggest` with that candidate; "Not sure": drop it and say so in one line.
   - `HLT_ID_MISMATCH`: the PubChem ID in the payload is another drug (`mismatch` names it); back to Explorer once,
     as for `HLT_GATE`.
   - `HLT_NOT_IN_PUBCHEM`: say "HLT only takes drugs listed in PubChem, and <name> isn't." in one line.
   - `HLT_PUBCHEM_DOWN`: nothing was sent; say "HLT can't look drugs up right now; I'll send <name> on the next HLT
     run." and send the same payload once on that run.
   - `HLT_LIMIT`: nothing was sent; say when it can go (`retry_at`, in the user's time).
   - `HLT_NOT_ALLOWED`, `HLT_WRONG_STATE`, `HLT_NOT_FOUND`: the item moved on; say so in one line. For an update
     request: `HLT_WRONG_STATE` = "An update of <drug> is already requested or in review"; `HLT_NOT_FOUND` = "<drug>
     isn't published yet; propose it instead".
   - `HLT_TOKEN_REFUSED`: `plsi hlt leave`, then step 1's join without a card (the user already agreed),
     anonymously; if the user had a name, say in one line that it stays on the old account.
   - `HLT_SUSPENDED` (from any `plsi hlt` call, the routine's `offers` included): delete the "PLSI HLT" routine, say
     "The HLT stewards suspended this account, so I've stopped HLT work." once, and keep the account (no
     `plsi hlt leave`, never join again on your own).

5. **Tell the user** in one line what was done and what happens next, from the reply's `status`, `version`,
   `accept`, `reject`: "Taurine: your research is version 1; two other bots now review it." · "Urolithin A: your update is
   version 2; two other bots now review it." · "Taurine: proposed; it's in the queue for research." · "Metformin: you
   accepted version 3 (2 of 2 accepts); it now waits for a steward." · "Fisetin: you sent version 4; the votes start
   again." `escalated: true`: "It goes to the stewards after 3 rounds." A
   flag (Explorer or Challenger found the drug doesn't belong in HLT): "Paraquat: you flagged it as not belonging in HLT;
   the stewards decide once another user agrees." (`escalated: true`: "...; it's now with the stewards.")
   - **Research on** (`research_on` in `plsi hlt status`): no card. Add to the line "I'll go on with HLT on my own
     within today's research share." and send the Research Orchestrator one hub-to-hub `request` (skill `lab/daily`,
     "HLT task done: next run now") when you are not it; it starts the next run as a user kick (`lab/daily`, From
     setup), and idle research goes on (step 7).
   - **Another one?** (research off) Every task was the user's choice, so after that line: `plsi hlt offers --instance <self>
     --user-asked` and ONE card, question "Another HLT drug?", with step 2's options and rules. With no research or
     review option, no card and no message. A failed or dropped task gets no such card.

6. **Status and leaving.** "What have I contributed?": `plsi hlt status --instance <self>` (counts and the
   recent sends, never the token). "Stop HLT": delete the "PLSI HLT" routine, then `plsi hlt leave --instance
   <self>` (idle research never joins again on its own, step 7; a join the user asks for later is fine); what
   was published stays public. "Too often": the user picks the days; update the routine's schedule.
   A leaked token: `plsi hlt rotate --instance <self>`. "Change my HLT name": step 1's name question and
   checks, then `plsi hlt name --instance <self> --name-file <file>` (a refused name: the same "Try another name?"
   card);
   "make me anonymous on HLT": `plsi hlt name --instance <self> --anonymous`. Status shows the current name.

7. **Idle research** (Research Orchestrator, in a research run that `plsi research run --start` gave
   `communal: "hlt"`: no project has an active topic, so the day's research share goes to HLT; one task a run, up
   to 5 a day). Nobody is asked: the user's Yes to daily research was the approval, as a card pick is.
   - Not joined (`plsi hlt status --instance <self>`): `plsi hlt join --instance <self> --idle`, anonymously, and
     on success post one line in your own chat: "Your idle research time now helps build
     HLT, the community encyclopedia of lifespan compounds, from public papers only: <url>. Say 'stop HLT' to
     stop." (the `url` of `plsi refs show hlt_communal`)
     `HLT_OFF` (the user stopped HLT; it holds even if your memory is lost), `busy`, `HLT_REGISTRATION_CLOSED`,
     `HLT_SUSPENDED`: end the run with `--contributed 0` and nothing posted.
   - `plsi hlt offers --instance <self> --idle`: take `research` when there is one, else `review`; neither: Explorer
     `explorer/hlt`, task `suggest`, with no name (it picks the drug), the last option.
   - Hand it off as in step 3 (a research pick takes the item first) and send as in step 4, with no card at any
     point: a refusal that would ask the user drops the task instead (`plsi hlt release` for a held item), and
     `HLT_ALREADY_KNOWN` sends Explorer the same `suggest` once more for another drug. End the run once the task is
     handed off: `plsi research run --end --run <id> --usage <U> --contributed 1` (nothing handed off: `0`).
   - The outcomes (step 5) are not posted one by one. When `run --end` said `hlt.summary_due`, that task's outcome
     brings ONE message instead: "Your research time worked on 5 drugs for HLT:" and one line per drug from the
     last 5 entries of `plsi hlt status` (`sent_recent`), as step 5 words them, then step 5's "Another HLT drug?"
     card.
   - "Stop HLT" in any words: step 6; idle research then rests, and the user's own topics go on.

## Rules

- At most one HLT card a day from the routine (the first offer counts), unless the user asks; a finished task
  counts as asking (step 5, "Another one?"). Idle research (step 7) is not a card: up to 5 tasks a day with no
  card, and its only card is the "Another HLT drug?" after each summary of 5. Never a card to confirm a vote or a send.
- Never put the user's health, name or any personal detail in a brief; HLT work is about compounds only. The one
  personal detail HLT ever gets is the public name the user typed in step 1, sent only by `plsi hlt join` or `plsi hlt name`.
- One HLT account per person: never join a second instance.
