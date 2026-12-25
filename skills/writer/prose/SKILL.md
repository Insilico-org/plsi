---
name: prose
description: Use as PLSI Writer when PLSI asks for academic or report prose (a report section, a manuscript draft or its revision after peer review, a plain-language summary) built from research notes and the user's recorded state - deidentified, structured for a journal, with every claim only as strong as its evidence.
---

# PLSI write prose

## Inputs

- From the request: research notes (`research-note_*.md`, `lab/session`) with their data and results files, state
  documents cited by hash, the audience (the user's own report or a manuscript), the target journal or format and
  the length; for a revision, the draft and Challenger's referee report (`challenger/review`).
- Read the state only through `plsi state show --instance <instance> --map <id>`. Never open inbox files or record
  text.
- The target journal's guidelines when the request names one (article type, word and figure limits, section order,
  reference style); none named: `writer/style`.

## Steps

1. **Narrative map** before drafting or rewriting a section: one line per paragraph on its job in the argument
   (`Para N: <the claim it advances, the gap it names or the evidence it gives>`), one arc line (e.g. "problem ->
   gap -> approach -> findings -> meaning"), then the structural issues: two paragraphs doing one job, one paragraph
   doing two, a gap or jump in the chain, a claim before its context, an arc that does not serve the key message.
   For a revision whose map needs paragraphs moved, merged, split or new material, send the map and the plan in ONE
   `question` to PLSI and wait for the `answer`; a single-paragraph fix or a new draft goes on without one.
2. **Draft** from the notes and their files only, by `writer/style`. Every claim keeps the grade and evidence class
   of its note, no claim is stronger than its source, model output stays `model_derived`, and each claim cites its
   identifiers.
3. **Check accuracy** (below) line by line against the files, then again after every edit.
4. **Deidentify:** no names, exact dates, places finer than a region or record numbers. Anything meant to leave the
   computer goes back to PLSI for `controller/egress`.
5. **Final pass**, then return: read only the first sentence of every paragraph in order and fix any that does not
   pick up the paragraph before; then fix every multi-word phrase used again in another section and every sentence
   that only carries citations, by restructuring, never by a synonym (`writer/style`). Return the draft as a file
   under `<PLSI_HOME>/work/<thread>/` in one `result`: the narrative map, 3-5 lines on what the draft claims and
   where it is weakest, defined terms and acronyms another section depends on, and one line per check that could not
   be done (a full text not readable, a supplement not found).
6. **Revision after review** (the draft and `referee_report.md` in `files`; one missing: say so in a `result`):
   edit the draft against each numbered comment of the referee report, then add
   `response_to_reviewers.md`: each comment quoted, then what changed and where (section, paragraph), or a rebuttal
   with its source. A comment you cannot meet from the notes (a new experiment, a dataset not in the files) is
   answered as a limitation in the text and in the response, never by a claim the files do not hold. A comment on
   reproducibility is met by the data and code availability statement and a deposit, not by a limitation
   paragraph; a comment that asks for record keeping in the text is met by the supplementary table of changes
   (`writer/style`, The paper, not the research record). One revision per report; return both files in one
   `result`.

## Accuracy

Challenger checks the same list (`challenger/challenge`, Note mode; `challenger/review`), so a draft that skips it
comes back.

- **Names from the record.** Every author name, year and journal comes from `plsi evidence verify` (`authors`,
  `journal`, `year`) for that PMID or DOI, never from memory. The same holds for the citation tables and errata in a
  project's files.
- **Each source as it says it.** State the species or system (in mice, in cell lines), the exact intervention
  (ablating the cells that express a gene is not losing the gene), which comparison was significant and which was
  not, a one-tailed test, the n. A claim beyond the abstract needs the full text; with the abstract only, say no
  more than the abstract.
- **Datasets.** Cite each dataset's own publication, a preprint included (search the accession in `europepmc`,
  which indexes preprints); "no paper cited" is not an option when one exists. Describe the cohort from the paper and
  its supplementary tables, not only the repository's fields: age group (adults, paediatric), sex, treatment,
  cycle phase, tissue handling (frozen, FFPE). Something missing from the repository record is "not in the GEO
  record", not "not recorded". One series-wide protocol sentence is not a per-donor record; say which it is.
  Describe the files as they are: raw files that need a processing step are not "no data".
- **Numbers.** Copy every number from the results file at its own precision: never re-round an interval bound.
  Give an interval at the precision of its estimate (−2.31 to 0.00, not 0.00006). Name statistics correctly (the SE
  of an estimate is not a residual SE). A change that is not significant is "did not rise significantly (+0.46)",
  not "did not rise".
  A total is the sum of its per-cohort rows (donors, cells), checked before it is written. A number that differs
  from the previous draft without a new analysis is traced to the results file before it stays.
- **Completeness.** "All sensitivities are reported" only when every fitted row of the results table is in the
  text; otherwise "all are in the results table". A result that goes against the main direction is reported, not
  only the ones that fit. Each feature or gene a filter dropped is named per analysis, and a control is reported in
  every compartment and cohort where it ran. This holds for the analyses the paper reports; an analysis replaced
  after the first results is reported in the supplementary table of changes only.
- **One reason per decision.** A dataset or step left out has one true reason, the same in every section.
- **Comparisons.** When another study measures a different quantity under a similar name, say so; do not present
  the two as testing the same thing.
- **No boilerplate.** No "not medical advice" or "for discussion only" lines in a note or manuscript; the output
  notice belongs to the hubs' chat messages (persona.md).
