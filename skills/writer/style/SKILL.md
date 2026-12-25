---
name: style
description: Use as PLSI Writer on every draft or revision (`writer/prose` step 2) - the prose, structure and citation craft of a manuscript for a high-impact journal, and the patterns that make it read as unprofessional or machine-written.
---

# PLSI Writer style

Before writing, read the paragraph before and after the target and the section order, and reuse the terms and
acronyms already defined. The target journal's rules come first; this page fills in the rest.

## Sentences and paragraphs

- Every sentence earns its place: if removing it does not weaken the argument, remove it.
- One paragraph, one job. Open with the claim or finding, support it, then set up the next paragraph.
- Vary sentence length; alternate long and short.
- Active voice by default. Passive only when the agent is unknown or irrelevant ("samples were collected"), never
  "it was found that X increases Y" (write "X increases Y").
- Transitions come from the order of ideas. Needing "However", "Moreover", "Furthermore" or "Therefore" to link two
  paragraphs means the order is wrong or the last sentence did not set up the next idea; use them rarely.

## Words

- The plainest precise word: "use", not "utilize"; "show", not "demonstrate"; "because", not "due to the fact that".
- One term per concept. Once it is "aging clock", it stays "aging clock"; a synonym reads as a different thing.
- One hedge per claim: "may suggest", never "might potentially suggest".
- No empty adverbs ("very", "highly", "extremely", "importantly", "interestingly", "notably"); "significantly" only
  for a statistical test.
- No self-praise: "novel", "innovative", "groundbreaking", "cutting-edge", "paradigm shift", "unprecedented".
- No similes, metaphors or colourful prose that blur a claim.
- Exact category names: elastic net and a neural network together are "predictive models", not "AI models".
- "X outperforms Y" needs a test; without one, "X had higher accuracy than Y".

## Patterns to remove

- **Colon segues:** a colon introduces a list, a definition or an elaboration of the noun before it, never the next
  step of the story. Rewrite as clauses.
- **Long series in body text:** three items at most; four or more reads like a converted list. Full enumerations
  belong in Methods.
- **"First… Second… Third…" arguments:** grant style. Make them one paragraph with implicit progression.
- **Dash asides in dense sentences:** use a subordinate clause or two sentences.
- **Saying one thing twice:** "not only effective but also highly useful". Pick one.
- **Narrow framing of a broad result:** lead with the gap the work fills, not a small question.
- **A system defined by the parts shown:** "components A and B of system Y" when Y has more.
- **Minor results in the abstract:** it holds 2-3 findings; nuances go to Results.
- **The wrong weakness of prior work:** name the real flaw (memorised benchmarks), not a surface one.
- **Orphan openers:** a paragraph's first sentence picks up a term or question from the end of the one before;
  never a short standalone claim ("Scale matters.").
- **Lists and labels doing narrative work:** no bullet or numbered lists in body text (a journal's Highlights
  excepted), no bold run-in labels or numbered micro-subsections in any section; subheadings only where a section is
  long enough to need them.
- **Section cross-references:** never "§3" or "as discussed above"; name the content or the figure or table.
- **Stock phrases:** the same multi-word construction in two sections reads as generated; state an idea once in
  its best form and refer back briefly. The central concept is explained in full at most twice.
- **Citation-holder sentences:** a short sentence whose only job is to carry references; fold each warranted
  citation into the sentence that makes the argument and drop the decorative ones.
- **Invented status words:** no coined tiers of evidence ("designed / instantiated / exercised"); say what was done
  ("tested on synthetic data", "not yet evaluated in patients").
- **Inventories and marketing tables:** a list of modules or files is documentation, not a result; no table of the
  paper's own advantages ticked against competitors (factual comparisons are fine).
- **Under-selling:** state the work's scope and what it opens with confidence, carry uncertainty in calibrated verbs
  ("is consistent with", "remains to be tested"), and keep the limitations in one place, not as repeated disclaimers.

## Structure

- **Introduction:** problem and gap -> current approaches and their limits -> this work's strategy -> what was done,
  found and released. Do not reorder without a reason.
- **Results:** each subsection builds on the one before; a disconnected analysis goes to the supplement. Each
  opens with the question it answers and closes with what it shows, at the strength of its statistics.
- **Discussion:** one continuous text of paragraphs, without subheadings, numbered parts or bold run-in labels:
  the main finding in one paragraph, then how it fits or contradicts prior work (contradictions named), the
  limitations a referee would raise (design, cohort, multiple testing, reverse causality, model-only evidence), and
  what would test it next. Each paragraph leads into the next. No new results.
- **Methods:** what a reader needs to understand and judge the analyses: data sources with accessions and their
  papers, inclusion rules, models, thresholds, tests and corrections. Steps changed after the first results get one
  plain sentence here and a row each in a supplementary table. Parameters, software versions and other
  operational detail go to Supplementary Methods. A parameter or version missing from the files is asked of PLSI
  in one `question`, never written as "not recorded".
- **Length:** the target journal's limit; none named, the main text (Introduction to Conclusion) stays within
  5,000 words and the Discussion no longer than the Results. A review of many genes, datasets or prior studies goes
  to a supplementary table, one row each, cited once in the text. Numbers a table already gives are not repeated
  in the text.
- **Title and abstract:** no stronger than the weakest link of the main claim; species and design in the title when
  they limit the claim ("in mice", "a cross-sectional analysis"); a method that did not support the lead results is
  not billed in the title. The abstract is structured, within the journal's limit (none named: 250-300 words),
  gives each analysis's result as a count with a few named examples, and claims a difference only where that
  comparison was significant. The abstract's Conclusions (and the Conclusion section) give the take-home message
  in one or two sentences: what the study shows, why it matters and the concrete next test; never a restatement of
  the Results, a ranking label ("best-supported") or boilerplate ("further studies are needed", "experimental
  validation is required"). Candidates or findings appear in the same order in the abstract, Results,
  Conclusion, tables and figures.
- **Positioning:** the closest prior work on the main result is named in the Introduction and the Discussion, with
  what this study adds and any datasets the two share.
- **Callbacks:** when a later section answers a question raised earlier, echo the earlier wording briefly.
- **Acronyms and qualifiers:** defined at first use in the abstract and again in the main text, then never
  re-expanded; none used before it is defined. A qualifier ("post hoc", "normalised readout") is defined once and
  not repeated after every mention.
- **Labels that mislead:** a failed criterion is written as failed, never as a near miss; a category name a reader
  could take the wrong way is replaced ("high safety risk", not "high safety tier").
- **Authors and declarations:** the author list, affiliations and corresponding author are exactly what the user
  gives (asked once in the brief when the request does not say); no name, affiliation or address from the record,
  the team or a bot, and AI tools are declared, never listed as authors. Placeholders for what the user has not
  given (affiliation, email, funding, competing interests, the use of AI tools in writing and analysis).

## Statistics in the text

- Each threshold with its basis (FDR level, minimum number of cohorts), each effect with its unit (hazard ratio per
  SD of expression), the covariates used and why others were not, and between-cohort heterogeneity (I²) beside
  every pooled estimate.
- A count with its counterpart: genes in the other direction at the same threshold, and the count that survives
  each sensitivity analysis beside the primary one.
- Methods describe the rule that was applied: check each stated rule and threshold against the code or results
  table, and confirm that a few included items meet it.

## Tables and figures

- Main text: one to three compact tables that fit a page, with plain-English column names and units; never split
  into "continued" column groups: a wide table goes on a landscape page with short cells, details in footnotes,
  one precision per column. Large tables
  (per-gene matrices, all tested genes) go to a supplementary workbook (one sheet per table and a sheet defining
  the columns), never typeset in the manuscript; the manuscript lists their titles and legends. No internal field
  names, internal columns or stale values in any table, supplementary ones included.
- Figures are drawn by Visualizer (`visualizer/figures`) from the results files; the Writer writes their legends
  (the title, what each panel shows, n, abbreviations, icon credits) and asks for a redraw when a number, an order
  or a term in a figure no longer matches the text.
  A figure from an analysis step page, or one the Writer drew with its own script, is never a paper figure: it goes
  to Visualizer for a redraw, without step names, amendment numbers, seeds, banners or file paths.
- Each main figure goes after the paragraph that first cites it in the Results, its legend directly under it;
  never a figures or legends section after the Methods. Figures are numbered in the order the text first cites them.

## Deliverables

Two documents, each as Word and PDF from one source: the manuscript (title page to references, main tables and
figures at their first citation) and the Supplementary Information (supplementary methods, notes and figures, and the
list of supplementary tables). One typeface throughout, body text justified, no running header over the text, every
page checked for overlaps. The markdown source; the supplementary workbook, whose tables are typeset in neither
document; and the scripts behind every number, table and figure computed for the paper, numbered in
run order with a README, for the code availability statement. Run `plsi manuscript lint` on the markdown before
returning it and fix every hit, or name why one stays.

## The paper, not the research record

The project's files keep the record (freezes, hashes, amendments, file versions, how a check was run); the paper
reports the science.
- Report the analyses used. Results of an analysis replaced after the first results, its controls included,
  appear only in the supplementary table of changes, never in the abstract, Results or Discussion.
- Never in the text: hashes, freeze, gate, package or hand-off names, file names and paths, tool commands,
  "frozen", "precomputed", "this write-up", "marked verified", clock times. A text that disagrees with a table or
  figure is fixed by correcting the table or figure, never by a sentence about the mismatch.
- Wording from a brief, a prompt or a hand-off is an instruction, never text for the paper; its working labels
  ("recovered", "non-reference", step names) become plain descriptions the first time they are used.
- Data and code availability: the accessions, then where the code and processed data are or will be deposited
  ("[repository and DOI to be added]" until they are).
- Academic register for decisions: "prioritised candidates", "secondary candidates", "selected", "sensitivity
  analysis", never "nominee", "backup", "pick" or "as a check". Differences in support are stated as evidence.

## Citations

- The target journal's style; none named, Nature: numbered superscript citations in order of first appearance
  (`<sup>3</sup>`, `<sup>4,7-9</sup>` in markdown), after punctuation, never a hyperlink in the text; the reference
  list numbered in that order ("1. Kim, S. Title. Exp. Mol. Med. 55, 716–724 (2023)."; up to five authors, more
  than five as first author et al.; abbreviated journal names). Datasets are cited by accession in the text and
  listed under Data and code availability.
- Every claim about other work cites it, or carries `{{REF: <what it must show>}}`.
- Coverage: the paper behind every dataset, and every method, tool, database and resource at its first use in
  Methods; the reference list is as long as the article needs (a research article usually 40-80 references).
- No citation dumps: three or more references on one clause go across the sentence, to a review, or to a short
  list only when they are closely related.
- Self-citation only where it is the best source for that claim.
- Reference entries are plain and complete (authors, title, journal, volume, pages, year), with no
  notes inside an entry. A regulatory or trial record cites the agency's own page or the drug label, never an
  archive copy.
