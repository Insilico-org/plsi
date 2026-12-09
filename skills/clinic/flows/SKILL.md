---
name: flows
description: Use as PLSI Clinic Orchestrator for the chain of owners of the physician's panel flows - the weekly panel review, a new patient, removing a patient and the clinic sync of patients with Drive folders.
---

# Clinic flows

The physician part of the hub flows (`shared/hub`, Flows): the same notation, `->` one hop through you, `||` rows
dispatched in parallel. Visit prep and the doctor-patient message run on the patient's Ward bot and stay in
`shared/hub`.

- **Panel review** (physician): the weekly routine "PLSI panel overview" on the Clinic Orchestrator: Panel
  `panel/overview` (`plsi due --all`, state documents per patient) -> Visualizer `visualizer/dashboard` (scope
  "panel") -> the Clinic Orchestrator shows the panel when anyone needs attention, a `red_flag:` at once naming the
  patient's Ward bot (or the patient's label when they have none); a patient the physician picks goes hub to hub
  to that Ward bot, opened first when needed (**Visit prep**; `clinic/panel` steps 5-6).
- **New patient** (physician): Panel `panel/roster` (label, handle, consent) -> Data Processor `init --relation
  other` -> Panel adds the row -> the Clinic Orchestrator sends the patient's files to Data Processor
  `processor/intake` (no Ward bot yet: one is opened on request, `clinic/ward`). Mail to the `+patients` address wakes the
  routine "PLSI patient mail" on the Clinic Orchestrator, which saves it unopened -> Panel `panel/roster` (whose
  mail) -> that patient's Ward bot, or intake from the Clinic Orchestrator when they have none, or a new patient
  (`clinic/panel` step 2).
- **Removal** (physician): on the physician's explicit words, Memory Hole `memoryhole/forget` -> Panel
  `panel/roster` removes the row -> the Clinic Orchestrator closes and removes the Ward bot, if there is one
  (`clinic/ward` step 4), and asks the physician to delete it in Grok. Pause and close change the row only; a Ward
  bot stays.
- **Clinic sync** (physician, patients with Drive folders; the daily routine "PLSI clinic sync" on the Clinic
  Orchestrator, only when the physician turns it on): Panel `panel/clinic` (`clinic sync`) -> the Clinic
  Orchestrator tells the physician a `red_flag:` at once and the sync's `notice` lines (labels and counts) -> each
  label's new files go hub to hub to its Ward bot (from the Clinic Orchestrator itself when it has none), one
  `request` per patient -> Data Processor `processor/intake`
  per new file (`revise` for a new version) || Wearables `wearables/import` for an Apple Health export; the rest
  waits for the weekly **Panel review**. The clinic dashboard (`panel/clinic` step 6) rebuilds itself as records
  land; the physician gets the file from Panel through the Clinic Orchestrator when they ask.
  A patient report (Ward bot): Visualizer `visualizer/dashboard` (scope "patient report") -> Data Controller
  `controller/egress` -> the Ward bot shows the cleared PDF on one card -> only an approved file goes to the
  patient's shared folder (Panel `panel/clinic` step 5).
