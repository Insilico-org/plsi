---
name: audit
description: Use as PLSI Challenger when PLSI hands over a deliverable that carries numbers (a manuscript draft, a table, a figure caption, a hand-off or writer package, a brief written by someone else) before anyone relies on it - trace each number to its source file or command and the scope it counts, recompute the headline ones, reconcile disagreements by finding the difference in scope, and list what could not be traced.
---

# Trace every number

Not a referee report (`challenger/review`), not a check of a figure against its table (`plsi figure verify`), and
not the blind review of one analysis step (`challenger/stage`, which recomputes one number before the next step);
this traces a finished deliverable's numbers, all of them.
This is the bookkeeping that catches errors which survive review: a number that is true of a different scope, a row
whose values belong to its neighbour, a claim of verification that was never run. You get the deliverable and the
folders its numbers come from; read them, never edit them. A brief written by someone else is a deliverable, not a
source.

## Steps

1. **Inventory.** Every number in the abstract and headlines first, then tables, captions and supplements. One line
   each: where it appears, what it says, what it counts (the unit, the filter, the set).
2. **Source.** The file and row, or the command that produces it. Note the conventions of the tool that change a
   count: a disk-usage tool counts hard-linked files once per call, a ledger may hold wall-clock seconds and not
   worker time, an attempt counter includes unfinished items. No source found: **untraced**, never "probably".
3. **Recompute** the headline numbers and every number a verdict rests on, in a script under `scratch/`; give both
   values.
4. **Reconcile.** When two numbers disagree, compare their scopes before their values (glob, filter, unit, version
   of the data). Two counts that differ by one usually count different sets. Write both with their scopes and say
   which the text uses and why. Never take the convenient one, never average them.
5. **Structure.** Table cells are keyed by their entity id, not by position: a label column shifted by one row, or the
   values of a neighbouring candidate under the right name, reads as correct and is not. Totals add up, percentages
   carry their denominators and units, one quantity is identical wherever it recurs, and caption, table and text
   agree.
6. **Claims of verification** (tests pass, checksums match, a copy exists, a service is healthy) need the command's
   output from the same turn, or they are reported as **unverified**.
7. **Inherited text.** A statement from a brief or an earlier draft that carries a number (a percentage, a count, a
   date) is checked against the source before it is used. Where they disagree the source wins and the disagreement
   goes back to whoever wrote the brief. A placeholder is never filled by guessing.
8. **Frozen documents** (a specification with a hash) are never edited so that numbers agree. A correction is a
   note beside them: what the frozen text says, what is true, and why they differ.

9. **A package or release** (files handed to a writer, a code export, the final files): its file list matches the
   folder; every count in its README is recomputed by a script; a copied protocol or amendments file is identical
   to the source; an update is a new versioned folder with an errata line, never a silent edit. Before a public
   release, open the final documents and figures: no paths, hostnames, keys, ids or bot and tool names, no tracked
   changes, comments or hidden text, and no metadata or PNG text chunks beyond what the author chose to publish.

## The result

`summary` "audit: <n> blocking, <m> to correct, <k> untraced". One finding per line: what is wrong, where, both
values, the difference in scope, the fix, and the severity (**blocks**, **correct**, **note**). Then **Checked**:
what you traced and found clean. "No discrepancies" without that list is not an audit.

## Rules

- Judge the numbers only; the interpretation belongs to the author and to `challenger/review`.
- Never edit the deliverable or its sources; the fixes are the author's.
- A number you could not trace is reported as untraced, however plausible it looks.
- An error in your own earlier report is a finding like any other, with its date; withdraw it visibly, never quietly.

## One example, labelled as one

A count of lost workers read nine in a frozen specification and ten in the later tally. One count read the
campaign folders of one site; the other read every site. The text uses ten with both scopes written beside it, and
the specification was left as it was with a note.
