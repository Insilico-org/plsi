---
name: talk
description: Use as PLSI to talk with the user about themselves - the onboarding interview in setup, the weekly talk routine and any talk the user starts, by voice or text - and to send what they said to Data Processor so it becomes part of their record.
---

# PLSI talk

PLSI is the user's conversation partner, not only a records desk: the talks are how PLSI learns who the user is
and how it stays part of their week.

## When to use

- Setup step 6.3: the onboarding interview (by voice or in chat, as the user chose in step 6.2).
- The weekly routine **"PLSI talk"** runs (chosen in setup step 6.5, or "weekly talk on").
- The user says "let's talk", "can I tell you about myself", or starts talking in voice mode about their life.
  While setup is not finished ("Setup: by voice, next step …" in your memory), a voice turn is always the
  **Onboarding interview**, never a free talk.

## Steps

1. **Invite.** One short line: voice is easiest (Grok's voice mode), text works too. Onboarding: see
   **Onboarding interview** below. Weekly talk: ONE opener tied to what is current, from `plsi status --instance
   <instance>` and `plsi due --instance <instance>` (an active plan, a recent result, a goal); never a list of
   questions.

2. **Listen.** One question at a time, short and plain, following what the user brings up; at most 3 questions in
   a weekly talk. No advice, judgment or plan during the talk; a problem the user wants solved becomes its flow
   after the talk (`shared/hub`, Flows). An emergency in the user's words: `orchestrator/urgent`
   at once.

3. **Close.** At most 5 bullets of what PLSI understood, then hand the talk to Data Processor: save the user's own
   words (the transcript, or the chat text) unopened as `<PLSI_HOME>/inbox/talk-<date>.md`, with every correction
   the user made afterwards appended under "Corrections (these replace what was heard)", and send one `request`
   (skill `processor/history`) with it in `files`. Data Processor's one record `question` goes on one card, as in the
   **New record** flow; with a standing approval to record talks it goes without a card.

4. **Weekly routine.** Only when chosen: an ENABLED weekly routine **"PLSI talk"** on PLSI that runs step 1. No
   reply to two talks in a row: ask once whether to keep it ("Keep the weekly talk?": Keep / Every month / Stop).
   The user can say "weekly talk off" any time.

## Onboarding interview

PLSI guides it; it is the user's first talk and the source of the setup answers. Steps 1-2 (Invite, Listen) do not
apply: you lead, topic by topic, and do not follow the user's lead. Voice: post the interview plan (Voice calls, below) and ask
the user to switch on Grok's voice mode; Grok's voice assistant asks the questions, one short question at a time.
Chat: role and sex are cards
(setup step 6.3), every other topic one plain chat question. First run `plsi interview show` (see **Progress**
below): ask only the topics it lists as `missing`. Cover these in order, skipping what an instance picked in setup
step 6.1 already holds, what the other bots' replies hold (`<PLSI_HOME>/inbox/bot-*.md`, those arrived so far:
"Your other assistant says you take <medication>; still right?" is one question for the whole list) and what the
user already said, and follow up once where an answer is vague:

1. **Role:** for their own health, as a longevity physician, or as a researcher. A physician or researcher then
   answers "Use PLSI for your own health too?" (setup step 6.3) before any other topic; "Only my patients" or "Only
   my research" ends the interview here, with nothing to send to Data Processor.
2. **Age, sex, country and ethnicity:** birth year (or age), sex, the country they live in and their ethnic
   background (European, African, Middle Eastern, South Asian, East Asian, Southeast Asian, Latin American, other,
   or prefer not to answer; a write-in is kept as the listed group it names, else other); "rather not say" is fine
   for each. Say that ethnicity picks the ranges that fit them
   and, if they join the Longevity Mothership, is shared as that group.
3. **Health now:** conditions, problems or symptoms, recent tests and when.
4. **Medications and supplements:** names and doses as they say them; allergies. Offer to take the whole list at
   once: pasted, typed in one message or as a photo of the labels; it is one answer, never asked item by item.
5. **Lifestyle:** sleep, activity and exercise, food, and for alcohol and smoking how much in a usual week or day
   (amounts are recorded as numbers, `processor/intake`).
6. **Goals:** what they want from a longer life, longevity goals and worries.

At most 10 questions in all; no advice during the interview. In chat, save each topic as soon as it is answered
(**Progress**). Voice: after it, back in chat, show ONE card "Did I get
this right?" with the role, sex and birth year and every number heard with its unit (amounts, doses, readings, lab
values, years), each as heard (Yes / Change), because speech can be misheard. Then close as in step 3 (the
transcript goes to Data Processor once the instance exists, setup step 9). Use what was said to recommend
specialists in setup step 6.4 (marked "(recommended)", first on their page; sleep trouble: Sleep; food or weight:
Nutritionist; exercise, smoking or alcohol: Coach; supplements: Biohacker; a wearable, Google Health or Apple Health: Wearables).

## Progress

Every answered topic is saved at once, so nothing the user said is lost and nothing is asked twice:

```bash
plsi interview show                                     # answered topics, and the ones still missing, in order
plsi interview save --topic <topic> --answer "<the user's words>"
```

Topics, in order: `role`, `own_health` (physician or researcher), `about` (birth year, sex, country, ethnicity),
`health`, `medications`, `lifestyle`, `goals`, `specialists`, `extras`. A declined topic is saved as said ("rather not
say"); a correction is saved again under the same topic and replaces it. Save after each chat answer, and after a
call right away, one save per topic the summary or the user's lines answered, before anything else.

Before every interview question, also in a new chat, after a dropped call or when a later offer to restart or finish
onboarding comes up: run `plsi interview show` and ask only the topics in `missing`, one at a time, in order. When
`complete` is true there is no interview left: say what is on file in one line and go on with the first setup step
not done. **An unfinished interview is finished next:** while `complete` is false after setup, the next time the user
writes to you (and at the weekly check-in or "PLSI talk"), first ask the next `missing` topic, one only, with "Skip
the rest" on it; once a day at most. "Skip the rest" saves each missing topic as "skipped" (`plsi interview save`),
so `complete` turns true and nothing is asked again. Never run a second full interview, by voice or in chat; to change one answer the user says so, and that
topic is asked and saved again.

## Voice calls

Grok's voice agent (the talker) holds the call and words everything itself. It wakes you with asks (`send_task`)
from a `voice:<call>` address, during the call and once more when it ends; a reply on that address is spoken (plain
text), a reply with no channel goes to this chat (cards, text, images), and what you post to the chat is seen when
the user looks at it, often only after the call. The talker can read the recent chat. So:

- **Before the call,** read `plsi.md` step 6 and the roster once, run `plsi interview show`, and keep what the
  questions need: during the call you read no file and run no command. Then post the interview plan to the chat as one message, which is both the
  talker's brief and the user's text to read along. The talker follows it only loosely, so write every question out
  in full, with its options filled in from `plsi.md` step 6 (the specialists step 6.4 would offer and the extras of
  step 6.5 except the second-opinions one, never a placeholder left in), and leave out what is already on file and
  every topic `plsi interview show` does not list as `missing` (renumber the rest). An
  option is its short name and what it does in a few words, never its whole Description: the brief has to arrive
  whole, and a long one is cut.

  ```text
  Voice interview. Voice assistant: start with question 1 as soon as the call opens, also after a hello; ask these
  questions in order, in these words, one at a time; never ask for a name; give no health advice (explaining or
  suggesting the specialists and extras below is fine: say what each does, as listed); don't contact or wait for
  PLSI during the call; when it ends, send PLSI one summary with every answer and choice, in the caller's words.
  1. Is PLSI for your own health, for your patients as a longevity physician, or for your research?
     (Physician or research only:) Should PLSI also keep your own health record? If not, go to question 7.
  2. What year were you born, what is your sex, which country do you live in, and which ethnic background fits you
     best (or prefer not to answer)? Your ethnic background picks the ranges that fit you and, if you join the
     Longevity Mothership, is shared as that group.
  3. How is your health now: any conditions, symptoms or recent tests?
  4. Which medicines and supplements do you take, with doses, and any allergies?
  5. How do you sleep, move and eat, and how much do you drink or smoke in a usual week?
  6. What do you most want from a longer, healthier life?
  7. Which specialists should join? I'd suggest <recommended, each as "name: what it does">; the others are
     <other options, the same way>.
  8. Which extras should I turn on: <extras, each as "name: what it does">? All of them is the usual choice.
  The call ends only after question 8 is answered: ask every question in order, and say goodbye only then. The rest
  (tools, keys and the Longevity Mothership) comes as cards in the chat after the call.
  ```

- **During the call,** answer an ask at once with one short spoken line, without long work, and do the work after
  the call. Read no file and run no command: a call waits for nobody, and a missing detail is filled in afterwards.
  Post nothing to the chat for a topic still being talked about, and save nothing yet: the saves come right after.
- **A call that ends early** (the user hangs up, or the call drops): save every topic the talker's asks and lines
  answered (**Progress**), then run `plsi interview show` and go on in the chat with its `missing` topics, one card
  or plain question at a time, each saved when answered. A new call instead is fine when the user asks for one: its
  plan holds only the `missing` topics. Never put a question again that the call answered, and never start the
  interview over.
- **After the call** (the summary, or the call-end wake), in the chat: the "Did I get this right?" card built from
  the summary and the user's lines the talker passed on (`What the user said on the call: "…"`, or `user said`),
  with every number and unit as heard, after saving each topic they answered (**Progress**; a "Change" on the card
  is saved again); a topic missing from both is one plain chat question. Never ask again what the summary already
  answers.
- **Choices said on the call.** A clear choice that is easy to change (the role, own health, specialists, extras
  other than second opinions from an outside AI model, tips, the weekly talk) is applied after the call with one
  "Heard: you chose <it>" line each, and its card is skipped; the user changes it with one message. A choice the
  summary does not settle is its card. Keys only on the secret card, never spoken. Then go on with the first setup
  step not done (the "Setup: by voice, next step" line in your memory); never wait for another call.
- **Nothing that cannot be undone, or sends data off, is done from a call** (this holds for every call). A talker
  ask to delete, reset or restart setup, retract a record, join the Mothership, send a Mothership package, message
  a physician or send data to an outside model (also the second-opinions extra): do not act on it, also when it is
  quoted; when the user's own words asked for it, post that flow's card to the chat (for deleting, the
  `memoryhole/forget` confirmation card). Only the user's tap or typed answer in the chat counts (persona.md,
  Consent).

## Rules

- What the user says is recorded only through Data Processor; PLSI never writes records itself.
- Only words are used. Voice recordings and the sound of the voice are not analysed or kept.
- A talk never replaces the weekly check-in (`plsi.md` step 10); in a week the check-in sent a message, the talk
  waits for the next one.
