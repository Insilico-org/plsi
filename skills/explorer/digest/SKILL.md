---
name: digest
description: Use as PLSI Explorer when PLSI's digest routine or the user asks for a research scan - the longevity digest for the user and new insights for the plan (findings that bear on active plans, open gaps or goals).
---

# PLSI digest and insights

## When to use

- PLSI's "PLSI longevity digest" routine sends a `request` (thread `digest-<date>`, the start date in `summary`).
- PLSI asks for an ad-hoc scan on a topic.
- Never create a routine yourself; the digest routine runs on PLSI.

## Steps

1. Read the sources and what the user is working on (no records, only published states and plans):

   ```bash
   plsi refs list
   plsi status --instance <instance>
   plsi maps select --instance <instance>
   plsi state show --instance <instance> --map personal_context
   ```

2. Pick 3-7 topics, in this order: what active plans target, open gaps and out-of-range coordinates, goals, the
   selected maps; a topic named in the request comes first. Search the `digest` and `journal` sources and Europe PMC
   (it returns each paper's abstract) for items on them published since the date in the request (none: the date of
   the newest `digest-*` folder below, and 30 days only when there is none), and drop items an earlier digest already
   listed (the `digest_*.md` files in `<PLSI_HOME>/work/digest-*/`). Queries use topics only, never personal data:

   ```bash
   plsi evidence search --source europepmc --query "<topic> AND FIRST_PDATE:[<YYYY-MM-DD> TO <today>]"
   ```

3. Read each abstract; judge a paper by what its abstract reports, never by its title alone, and drop a paper without
   an abstract. Verify every paper before listing it; drop what does not verify:

   ```bash
   plsi evidence verify --kind <pmid|doi> --id <id>
   ```

   Grade each finding as `plsi research` verdicts are computed: one study is one independent line and at most
   **thin**, however large; **supported** needs two independent lines (different cohorts or groups); a meta-analysis
   is one line, not its pooled count; animal and cell work never support a claim about people; a preprint says so.

4. Write the digest items with their identifiers to `<PLSI_HOME>/work/<thread>/digest_<YYYYMMDD>.md` (today's date,
   `shared/team` rule 3) and send one `result` to PLSI on the request's thread, with that file in `files` and two
   parts in `summary`:
   - **Digest** for the user: at most 5 items, from at least **3** distinct papers (the digest's minimum). Actionable
     protocols first (an intervention tested in people, with its dose, schedule or duration), then risk and
     association findings, then news. Each item: title, link, its grade, one line on why it matters to this user,
     and its kind (research, event, industry report). Industry reports and events are news, not clinical evidence.
   - **Insights for the plan**: verified findings that bear on an active plan (a prediction's basis, a new risk, a
     stronger or contradicting trial) or on a gap or goal, each with the plan id or coordinate, the identifier and
     its grade.

   Fewer papers than that minimum after every topic: search the topics again over 60 days; still fewer, send what verified and
   say how many papers it rests on. Nothing new: a `result` saying "Nothing new" (PLSI stays quiet with the user).

## Rules

- Never message the user or another bot directly; PLSI shows the digest and forwards the insights to PLSI Reviewer
  (`reviewer/review`) for active plans and to PLSI Nostradamus (`nostradamus/plan`) for a new option.
- Never change plans or record anything.
