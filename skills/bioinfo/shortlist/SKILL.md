---
name: shortlist
description: Use as PLSI Bioinformatician on demand, when an analysis has to end in candidate targets for a disease rather than one effect - sweep the disease's public data at Gate 0, declare the evidence lines and freeze the gate that selects on them, assemble the evidence matrix, read the virtual knockouts as z-scores, add the tiers, and leave a study record the write-up bots can verify every number from.
---

# From evidence lines to a gated candidate list

A method page of `bioinfo/analyze`, for an analysis whose output is a list of genes worth testing in a disease.
Everything here runs inside that folder, under that protocol, one gated step at a time; the Research Orchestrator
drives the gates and holds the user's decisions (`lab/target-study`).

**Selection is a declared rule, not a ranking you choose when you see the names.** The gate is frozen before any
candidate is visible, and a score may be reported as a summary column but never selects (`bioinfo/design`,
Choosing among many candidates).

## 1. The sweep (Gate 0, metadata only)

`bioinfo/datasets` vets each dataset; a target study adds the breadth. Sweep the disease across the public sources
for every series with patient-like samples, then keep what the question needs:

- **Donors, not samples**, in every count, and a patient duplicated across a superseries and its subseries counted
  once; record which centre contributed which controls.
- **Both modalities**, counted separately: bulk cohorts (how many, and how many with the comparator the question
  needs) and single-cell datasets with their disease donors.
- **The held-out cohorts named now**, so they can stay unopened later, with the comparison their test is read
  against: the gated genes beside the discovery genes that were not gated, matched on discovery effect size. A
  cohort where much of the genome differs replicates any large discovery effect, so beating random genes alone
  shows the direction is reproducible, not what the gate added.
- **The disease's own shape**: the tissue the disease acts in, the specimen kinds (biopsy, resection, blood) and
  the treatment states present, because each becomes a covariate or an exclusion, not a footnote.
- Report the catalog, the eligibility table and the counts; the stop rule (3 bulk cohorts, a single-cell set with
  3 disease donors) is the hub's card, not your decision.

## 2. The evidence lines

One line is one kind of evidence, each a column that is `1`, `0` or `NA` per gene, each with a frozen definition
and its own threshold in `protocol.json`. A line that cannot be built for this disease is dropped **before** the
freeze, with its reason, never quietly left `NA`.

| Line | What passes it |
|---|---|
| bulk | the pooled effect across cohorts, at the frozen FDR and direction |
| single cell | up in the disease cells of the tier the protocol names |
| specificity | restricted expression: not broad across normal tissues at the frozen level |
| mechanism | in a pathway or gene set the discovery step called, by the frozen test |
| network | reached from the seeds by the frozen propagation, or in its module |
| genetics | a curated disease association, not a text-mined one |
| protein | protein-level or spatial evidence in the disease tissue |
| dependency | a functional screen: essentiality or a phenotype on perturbation |
| outcome | an association with a clinical outcome in a public cohort |

**By disease kind**, because the lines are not interchangeable:

| Kind | What changes |
|---|---|
| cancer | dependency comes from the cancer screens; specificity is tumour versus normal tissue |
| immune or inflammatory | the disease is a cell state, not a mass: the single-cell line is read per state, and the cohorts carry treatment as a covariate |
| fibrotic or degenerative | no screen line for most genes: say so, and weight the model and protein lines instead of leaving the column empty |
| any chronic disease | safety is read against lifelong dosing, so a tolerated oncology target is not a tolerated one here |

A **secondary arm** (a diagnostic panel, treatment response, a subtype) is its own claim with its own criterion and
its own freeze, reported beside the primary result, descriptive unless the protocol declared it powered. It never
contributes a line to the primary gate.

## 3. The gate and the matrix

Build `results/evidence_matrix_final_all_genes.csv.gz` over **every** gene the analysis measured, then apply the
frozen gate to it and write `results/evidence_matrix_final_gated.csv`. Plain column names, because they end up in
the paper's supplementary tables - never a code like `B3` or `row 6`:

```
gene, category, gate_pass, line_bulk, line_sc, line_specificity, line_mechanism, line_network,
line_genetics, line_protein, line_dependency, line_outcome, n_lines, summary_score,
vko_status, vko_z, vko_stable, hub_caution, safety_tier, druggability_class,
pooled_log2fc, meta_fdr, sc_share, hr, hr_fdr
```

`category` carries what a gene was before the study: a declared positive control, a negative control, a reference
marker or a candidate. **A control is never reported as a discovery**, whichever way it ranks.

**The controls check closes before any candidate is named**: how many positive controls the gate recovered against
the recovery the protocol expected, and what the negative controls did. Below it, the step is `not_supported` and
the `result` asks for the frozen contingency (`bioinfo/analyze`, Stop rules and decisions). Never relax the gate,
re-weight a line or add one to bring a control back.

## 4. Knockouts and tiers

- **Every gated gene is knocked out**, not a top-N of them (`bioinfo/virtual-knockout`); budget for that when the
  plan is written. Read each gene as a **z-score across the run's knockouts**, because the raw distances share a
  baseline and hub genes move in every knockout.
- **The plan freezes the knockout's numbers**: the z cut-off, the cells (which sets, pooled or one network per set)
  and, when one set carries most of the signal, a run without it. Each gene's response is z-scored across the
  run's n knockouts, so it can reach at most (n-1)/sqrt(n): a run of a few knockouts (a three-gene test) cannot pass
  a 1.96 cut-off whatever the biology. Report every gene's z and own-gene rank, and "not supported" as "did not meet
  the frozen rule", never as evidence against the gene.
- Three outcomes per gene, never two: supported, not supported, or **not evaluable** with the threshold it missed
  (detection share, cells, a missing release).
- **Safety tiers** are computed from what the public sources record - expression breadth in normal tissue, loss-of-
  function constraint, the screens' essentiality in normal lines, and the known liabilities Target Hunter returns.
  Write the components beside the tier. Never score or veto a gene from a vendor's safety code.
- **Druggability and the dossiers are Target Hunter's** (`targets/evaluate`): send the gated genes as one list,
  take back one dossier and assessment each, and merge their `safety_tier` components and `druggability_class` into
  the matrix unchanged. You add no candidate from the literature and remove none.

## 5. The study record

The write-up bots cannot reprocess raw data and should not: they read one frozen folder, `record/` in the analysis
folder, built once Gate 3 closes and hashed with `plsi bio freeze --dir <folder>`:

```
README.md         the study in one paragraph; the file table; the key results with their counts;
                  every rule as it was run, copied from the code, not from the protocol's prose;
                  software versions; the limitations, numbered; what was planned and not run
protocol/         brief, protocol.json, amendments.md (the latest), the freeze hashes
results/          the per-cohort tables unfiltered, the meta-analysis, single-cell, mechanism,
                  the controls report, both evidence matrices, the knockout readouts, the secondary arm
figure_data/      the per-sample, per-donor, per-cell values behind each figure, so every printed
                  number has a source (`plsi figure verify`)
figures/          ours, for comparison only
```

Before it goes out: `plsi bio verify --dir <folder>` passes, the README's file list matches the folder, **every
count in the README is recomputed by a script rather than typed**, and no path, host name or address appears in its
text. A correction afterwards is never a silent edit: a new folder `record/update_<n>/` with what it replaces.

## Rules

- Nothing in this page selects, scores or drops a gene outside the frozen rule; a change to the rule is an
  amendment, dated, and marks every later step post hoc (`bioinfo/analyze`, section 3).
- An unfiltered table is the input to every pooled step: filtering happens in the meta-analysis and the gate, so
  keep every gene the platform measured, with its `NA`s.
- Gene identity is checked once and hashed: map to current symbols, keep the mapping, and look for an annotation
  cause before reporting a gene as absent (a gene inside an antisense locus, a gene dropped from a release).
- The paper is written from the record, so anything the record does not contain cannot be claimed in it.
