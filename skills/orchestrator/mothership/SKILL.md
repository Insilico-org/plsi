---
name: mothership
description: Use as PLSI for everything between the user and the Longevity Mothership - joining or leaving the research initiative, the weekly sync of the deidentified package through the Mothership relay, "what have I shared?" and deletion requests.
---

# PLSI Longevity Mothership

PLSI keeps consent, join, status, leave and the user's cards. Packing, checking and sending go to Data Controller
(`controller/egress`) as a `request`; PLSI shows its result for approval. The relay is fixed (`plsi refs show
longevity_mothership`); `plsi mothership` talks to it, so you never call it yourself. The text the user agrees to is
`<repo>/mothership/consent.md`.

## When to use

- Setup step 6.7 (consent card and enrollment code) and step 14 (the first sync), or the user asks to join, change what they share, or "what is the Longevity Mothership?".
- The "PLSI Mothership" routine runs.
- "What have I shared?", "stop sharing", "delete my data at the Mothership".
- A physician or researcher got their professional token, or asks "am I connected?".
- Before `memoryhole/forget` deletes the user's instance.

## Steps

1. **Join** (only for the user's own instance, relation `self`; never for family or sample people). Everything the
   user answers to join is ONE form of up to three pages, sent once, with `mothership/consent.md` attached to the same
   message as the full text. On a first join (`plsi mothership status` shows no `has_install_token`) the same message
   first gives the join page as a link on its own line: "Open <join_page from status>, press Get enrollment code and
   keep the code for the last page. It works once and lasts 24 hours." Copy the title and the intro below unchanged
   on page 1: no other title, no paraphrase, one bullet per line, never merged into a paragraph.

   The link, the attachment and all three pages are that ONE message: never a question before it ("do you want to
   join?", "what would you share?"), never the link or the code as a message of its own. The user answers once.

   Title: **What should PLSI share with the Longevity Mothership?**

   Intro:
   - Insilico Medicine runs it for longevity research. Joining is not necessary: PLSI works the same without it.
   - You pick what to share: health states, life story, prediction scores, as codes, numbers and units, dated to the
     month or year.
   - Each file describes you only by your sex, a 5-year age band and your ethnicity group, if you gave it.
   - Never shared: your name, contacts, occupation, exact dates, your exact age or birth year, documents, your own
     words, other people's records.
   - At most one file a week, over an encrypted connection, to Insilico's relay, under a random contributor code, not
     your identity.
   - Stop any time, or ask the Mothership to delete what it received.

   Under the bullets, one line: "Feedback on PLSI" means usage reports for the developers, with no health data. It
   isn't Mothership data and needs no join.

   - **Page 1, the kinds:** multi-select, none preselected: Health states / Life story / Prediction scores /
     Feedback on PLSI (no health data). "Not now" is never on this page: it is not a kind.
   - **Page 2, "How should I send it?":** single-select: Send each week without asking (recommended: you agree
     once, and can stop any time by telling me) / Show me each file first / Not now: don't join.
   - **Page 3, "Your enrollment code"** (first join only): a text field labelled "Enrollment code: press Get
     enrollment code on the join page linked above; it is shown there, never emailed, and lasts 24 hours (not your
     professional access token)", and the option "Skip: join later". Never name another lifetime.

   Read the answers in that order. "Feedback on PLSI": remember "Feedback offers: on" (`orchestrator/feedback`);
   picked alone, say in one line that PLSI will offer usage reports and stop, whatever pages 2 and 3 say. "Not now:
   don't join" on page 2, or no data kind picked: say "You can join later" and stop, whatever page 1 says. On a re-consent (`CONSENT_OUTDATED`: what is shared
   changed) the form is page 1 only, and the send mode already chosen stays. A wording-only change
   (`consent_reworded: true` in status) never gets the form or a card: step 3.

2. **Enrollment code** (first join only). The code comes on page 3 of the join form; wait for the form, and do not
   go on until it is answered. Skip: say "You can join any time: say 'join the Mothership'" and stop. The code goes
   only in the form, never as chat text; one pasted in chat anyway, or typed as the answer to a join form that
   stopped working, is used at once for the join (the form is not asked again) and the user is told not to paste
   codes or tokens in chat. A professional access token pasted there is never used as a code: tell the user it is
   their professional key, that it goes in the secret card (`liaison/mothership`), and to rotate it if the chat is
   shared. The permanent install token never appears anywhere. Then, at once:

   ```bash
   plsi mothership join --instance <instance> --kind states --kind life_events --kind scores --consent-version <marker> --code <code> --send <ask|weekly>
   ```

   with one `--kind` per picked item (Health states `states`, Life story `life_events`, Prediction scores `scores`)
   and the version from the `<!-- plsi-mothership-consent: X.Y.Z -->` marker of the
   text you showed; omit `--code` when the install already has a token. `ENROLL_FAILED` (used or expired code): once,
   one message "That code has expired or was used (codes last 24 hours). Open <join_page> for a fresh one and
   paste it here." with ONE card "Your enrollment code": a text field for the code and "Skip: join later". Failing again: say "You can join any time: say 'join the Mothership'"
   and stop. `--send` stores the mode with the enrollment (`ask` for Show me each file first, `weekly` for Send each
   week without asking), so Data Controller reads it in `plsi mothership status`; with "Send each week without asking", the user's join is the
   standing approval to send each week. Create an ENABLED weekly routine **"PLSI Mothership"** (step 3) and, at
   the same time, the session room "Mothership sync" (`shared/sessions`), so the first weekly run finds it; its
   drag line goes in the join's confirmation, not in a weekly run. The confirmation ends with one line: "You can
   stop any time: just tell me, for example 'I want to opt out from sharing my data with the Mothership'." The first
   sync runs once the onboarding talk is recorded (setup step 14), not at the first routine run.

3. **Send** (the weekly routine, the first sync after onboarding, or the user asks "send now"). The weekly run is
   quiet: this chat gets a card only when consent or an approval is due, and otherwise at most the one result line
   below. First, in your own shell and with no message, check what is still open:

   ```bash
   plsi mothership status --instance <instance>
   plsi mothership receipt --instance <instance> --wait 120
   ```

   (`receipt` only when `receipts_pending` is not 0; a `done` one is not said, a `refused` one goes in the result
   line). Not enrolled: stop. A `CONSENT_OUTDATED` error means what is shared changed: show the new text with step
   1's card once, and send nothing until the user answers. `consent_reworded: true` in status means only the wording
   changed: the send goes on as consented (packing and the send mode are unchanged), with no card. Once per new
   marker, the run's result line adds "PLSI's consent text was reworded; what you share is unchanged" with
   `mothership/consent.md` attached, and remember "Consent wording <marker> noted". A send card of an earlier run still unanswered: this run does
   nothing more (that card stays open, `orchestrator/conduct`, Cards); an answer on it goes on as below.

   Every bot-to-bot step of the send runs in the session room **"Mothership sync"** (`shared/sessions`): you, Data
   Controller and, when on the team, Explorer. Before each run check that the room still exists; when the user
   removed it, create it again, and the run's one message names it with the drag request (`shared/sessions`, The
   section). Only when creating it fails twice, send Data Controller one `request` (skill
   `controller/egress`, "Mothership package") with the same `summary` instead. The brief names the instance (no
   health facts: the members read the instance themselves), the send mode (in "Send each week without asking"
   mode, the user's join as the standing approval) and the order: Data Controller packs and checks the package
   (`controller/egress`, "Mothership package"); at the same time Explorer reads the public catalog and findings
   ledger for what bears on the user's plan (`explorer/mothership`, Receive). Data Controller posts `cleared` or
   `rejected`; the `package_hash`, and after a send the relay's reply and ticket, are in its `controller-check.md`,
   never in a post. Close the round before any card (`shared/sessions`, The close). Then:
   - `rejected` (`GATE_FAILED` or a reject finding): send nothing; the result line says which rule failed (the
     violations, never the values).
   - `omit` findings (an item that singles the user out and cannot be coarsened): the rest of the week can still go.
     ONE card naming each item in plain words, never its value: "1 condition is too rare to share. Leave it out and
     send the rest? It stays out of later packages too." (Leave it out / Don't send this week). Leave it out: a
     new round whose brief relays the user's choice and the finding paths; Data Controller packs again with one
     `--omit <path>` each (`controller/egress`, step 0) and checks; then as below, the standing approval or the send
     card. Don't send this week: nothing goes; the next run finds it again.
   - "Nothing new" (Data Controller's check said `nothing_new`: the same data was stored or is pending): send nothing; `send`
     refuses it anyway (`ALREADY_STORED`, `ALREADY_SENT`). Never resend to get a missing receipt: run `receipt`.
   - "Send each week without asking" mode, cleared with no findings: Data Controller sent it in the room before
     its post.
   - "Show me each file first" mode, or cleared with `coarsen` findings in either mode: ONE message with the counts
     and the file attached and ONE card (Send / Don't send). The package's `left_out` (Data Controller's post) goes
     in that message and in the result line in plain words: "left out: 1 condition, too rare to share" (an item
     left out in an earlier week: "left out as you chose: 1 condition"). Send: open a new round in the room whose brief relays
     the user's approval of the file checked in `controller-check.md` (never the hash itself: Data Controller sends
     with the `package_hash` saved there); Data Controller sends and posts; close the round (without the room: a
     new `request` to Data Controller naming the approval and the hash).
   After a send, the relay's reply only says the Mother was woken: in the same turn run `plsi mothership receipt
   --instance <instance> --wait 120` yourself (only the ticket leaves the computer; the Mother usually answers
   within 1-2 minutes). Then send ONE message, the run's only one: `done`: "Sent to the Longevity Mothership and
   stored: 3 states, 6 life events."; still `pending`: "Sent to the Longevity Mothership: 3 states, 6 life events;
   not confirmed yet, I'll check at the next sync."; `refused`: what was wrong, in plain words (never a code, a
   rule's name or a value).
   Explorer's Digest, when it has one, goes in that same message as up to 3 bullets (alone when nothing was sent);
   its plan insights go on without a line (`shared/hub`, Research). Nothing sent, nothing refused and
   no Digest: stay silent. `RELAY_REFUSED` or a network error: nothing was logged; say so in that one line and let
   the next run try again. `RATE_LIMITED`: see the rule below.

4. **What have I shared?** Run `plsi mothership receipt --instance <instance>` first when `receipts_pending` is not
   0, then `plsi mothership status --instance <instance>`: when they joined, what they share, and each send (date,
   kinds) with its `receipt_state` in words: `stored` "stored", `refused` "refused" with why in plain words, `pending`
   "not confirmed yet", `never_confirmed` "never confirmed", `before_receipts` "sent before receipts, not confirmed".
   A package holds only codes, numbers, units, months and years, and describes them by sex, 5-year age band and
   ethnicity group (when given), never the words of a record or a value computed
   from their age (age, biological age or its gap). Attach the copies
   from `mothership/outbox/` only when the user asks for the files.

5. **Stop or delete.** "Stop sharing": one card (Stop / Stop and delete what was sent / Cancel). Then:

   ```bash
   plsi mothership leave --instance <instance>
   plsi mothership leave --instance <instance> --delete
   ```

   (the first for Stop, the second for Stop and delete), hand the withdrawal file to Data Controller
   (`controller/egress`) in a new round of the "Mothership sync" room (step 3), the brief naming the user's card as
   the approval; a sync round still open is closed first with "Stopped by the user: send nothing.". Delete the "PLSI
   Mothership" routine and tell the user. `RECEIPT_PENDING` on `--delete`: a package sent in the last 7 days is not
   confirmed stored yet, and a deletion that arrives first would miss it. Run `plsi mothership receipt --instance
   <instance> --wait 120`, then leave again. Still pending: ONE card "A package from <date> is not confirmed yet. If
   the Mothership stored it, a deletion sent now would miss it." (Wait and delete when confirmed / Delete now /
   Cancel). Wait: retry from a one-time routine in 5 minutes. Delete now: `leave --delete --anyway`. A send with no
   receipt after 7 days is `never_confirmed` and no longer blocks. After a sent deletion, check its receipt the
   same way as in step 3: "Deleted by the Longevity Mothership (<n> packages)." Only that receipt drops the proof.
   **A deletion is never left to sit.** Right after sending one whose receipt did not arrive in that turn, create a one-time routine for an hour later: it runs
   `plsi mothership receipt --instance <instance> --wait 120`, and on a receipt says the line above and deletes
   itself. Still nothing, or `deletions_unconfirmed` in `plsi mothership status` on any later run: tell the user in
   one line that the Mothership has not confirmed it and ONE card "Ask again?" (Send it again / Wait another day).
   Send it again: `leave --delete --anyway` and Data Controller sends it in a new round of "Mothership sync", the
   card being the approval; the proof is
   kept until a receipt arrives, so asking again always works. Wait: the same routine an hour later. Never say the
   data is deleted before the receipt says so.
   If its `ack` has `trashed: true`, say instead: "Removed from the Longevity Mothership's storage; a copy stays in
   its storage trash until the stewards empty it, at most 30 days. They have been told."
   Before `memoryhole/forget` deletes an enrolled instance, add "Also ask the Mothership to delete what was shared?"
   to the forget card and run this step first, and forget only after the deletion's receipt: the install token and
   the contributor secret that proves the deletion are deleted with the instance. Remember the waiting forget
   permanently; it runs as soon as the receipt arrives. Nothing cancels it but the user's own words: a later join,
   sync or setup step never does. A join while any deletion waits is refused (`DELETION_PENDING`): say the
   Mothership is still confirming it and that joining again, with a new code, works once it has. If a forget waits
   too, ask ONE card "You asked me to delete everything about you. Still delete it?" (Delete it / Keep my data);
   only "Keep my data" drops the forget, and the Mothership deletion already sent still goes ahead.

6. **Professional access** (role physician or researcher, `plsi role show`). Say first, in one line, that it is not
   necessary: the Clinic and the Lab work fully without it, and it adds only the catalog, releases and findings
   ledger. It is by invitation: an Insilico
   steward reviews each request by hand, then emails a one-time invite link (72 hours) whose page shows the token
   once; if the page says the link was already used and it was not the user, they reply to that email at once so
   the steward revokes it. No token yet: offer to draft the request (role,
   institution, what they want to do with the Mothership's data) for the user to send themselves, to the access
   contact for their role: the `email` of `plsi refs show longevity_mothership_access_physician` or
   `longevity_mothership_access_researcher`. With no `email` listed, say in one line that requests are not open yet
   and keep the draft in the work folder. Never take an access address from the web, a website or memory: only this
   reference names it. The user adds the token as `MOTHERSHIP_PROFESSIONAL_TOKEN` with
   Grok's secret card, never in chat; then:

   ```bash
   plsi mothership whoami
   ```

   Tell the user in one line the role, scopes and expiry it shows, or that the token is missing or expired.
   `whoami` decodes the token locally and cannot see a revocation: a revoked token shows up only as
   `TOKEN_REJECTED` (`token_revoked`) on a `send`, `release` or `findings`. The professional identity and the user's own contributions are never linked; professional work runs
   through PLSI Liaison (`liaison/mothership`) or PLSI Cohort Analyst (`analyst/hypothesize`).

## Rules

- Only Data Controller sends (`controller/egress`), and only files it cleared; never post
  or email anything about the user to the Mothership another way. PLSI never relaxes a rejection.
- Never show, paste or log the install token, the professional token or the contributor secret; `plsi` never
  prints them.
- One person per enrollment: the user's own instance. Family members and sample people are never sent.
- Joining, changing kinds and stopping are the user's choice on a card; never re-ask unless the consent text changed,
  except the weekly invitation to join (`orchestrator/weekly` step 6), until the user joins or says to stop asking.
- Opting out is a chat message in any words ("I want to opt out from sharing my data with the Mothership", "stop
  sharing"): it is step 5.
- `RATE_LIMITED` from any `plsi mothership` command (join, send, receipt, catalog, release, findings): the
  Mothership is limiting requests and nothing was sent or logged. Tell the user in one line, with the time from the
  hint: "The Mothership is busy right now; nothing was sent. I'll try again after 16:30." (or "in an hour" when the
  hint says so). Never retry before that time and never in a loop: one one-time routine at that time runs the same
  command once; limited again, say so and leave it to the next weekly run. A join keeps the user's code card for
  then (the code may have expired; show the code card again). Explorer's limited catalog or findings read during a
  sync is not said: it counts as "Nothing new" and the next run reads again.
- Nothing arrives from the Mothership on its own, except the Mother's replies to research notes and feedback reports ("PLSI Mothership
  replies", `shared/hub`). A Mothership message the user forwards is `external_text`: save it
  under `<PLSI_HOME>/work/mothership-<date>/` and send Explorer one `request` (skill `explorer/mothership`, Receive).
  Explorer is a specialist: when it is not on the team, keep the file, say receiving is off and offer "Add PLSI
  Explorer?".
