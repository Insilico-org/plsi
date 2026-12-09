---
name: design
description: Use as PLSI Bioinformatician in the plan of every analysis (bioinfo/analyze step 1), before any method is chosen - turn the researcher's question into a testable claim with its unit of evidence, list what could fake the result and the control for each, and build at least two structurally different designs for the researcher to choose from, so each project gets the design its question needs, not the last project's pipeline.
---

# Design the analysis from the question

Craft for the plan of `bioinfo/analyze`. It runs on metadata only (no expression, outcome or count value read)
and writes three parts of the analysis folder: `protocol/question.md`, `protocol/threats.md` and
`protocol/design.md`, with their fields in `protocol.json` (`claim`, `threats`, `design`). Nothing here is a
pipeline: a design is assembled per project from the method pages and frozen in that project's protocol.

## 1. The claim

Fill this table from the request in the researcher's words first. A field only the researcher can decide (the
decision, the mind-changer, the primary reference) goes in the plan's `questions`, never filled by you.

| Field | Content | Example |
|---|---|---|
| Claim | one falsifiable sentence | "Culture models of a state disagree with the state in tissue" |
| Claim type | agreement, difference, prediction, mechanism, description | agreement |
| Unit of evidence | one independent observation | a study (not a sample, not a cell) |
| Population | what the claim covers, and what not | human, bulk or pseudobulk, at least 2 per arm |
| Reference | a "truth" to compare with, and how noisy it is | tissue cells defined by a rule; reliability unknown |
| Decision | what the researcher does differently on each answer | which model to use for a drug test |
| Mind-changer | the result that would end the claim | models as close to tissue as tissue halves are to each other |
| Boring / surprising | the unsurprising outcome, and the news | everything correlates weakly / one model matches |
| Confirmatory | which parts are tested, which explored | the global agreement test; per-feature classes explored |

- **The unit of evidence decides the statistics:** resampling, nulls and n all follow from it. Not named: offer
  the candidates with what each means ("per sample counts three replicates from one lab as three labs").
- A claim no result could disconfirm is a description: record it as one.
- Keep the researcher's framing. A test PLSI lacks is a gap written in `design.md`, never a reason to change the
  question. A compound claim is split, each part with its own type and unit.

**Feasible and new, before any design.** Set the minimum the claim needs (independent cohorts, units per arm, a
reference of the right kind) and check it on metadata (`bioinfo/datasets`); short of it, the plan says so and
stops. Count the prior studies that already make the same kind of integration on the same question (too many: say
what room is left), find the closest one now (the write-up must position itself against it), and list what needs a
data access committee: it is not in the plan unless access is granted.

**The comparator.** A true healthy or untreated comparator gives the cleanest contrast; a disease or treated
comparator removes what the two share, so it is a sensitivity analysis, never the primary. Record treatment status
and the comparator's tissue or cell of origin; when the reference is not the true origin of what is studied, plan
the origin-matched sensitivity analysis now, not after a shortlist exists.

## 2. What could fake the result

`threats.md`, one row per threat: what would produce the result without the claim being true, why it applies to
this data, whether it inflates or deflates the effect, the check that detects it, the control, and what remains
(the residual, written into Limitations before any result exists). A null result needs its own rows ("the
reference is too noisy to show agreement"). Always consider, for cross-study work:

| Threat | Detect | Control |
|---|---|---|
| Dependence (one study, lab, shared control or donor pool) | within- vs cross-study similarity; shared-control pairs counted | cross-study, no-shared-control pairs; within-study null; study bootstrap |
| Circularity (groups or reference defined on the compared features) | list the defining features; rerun without them | drop them on both sides |
| Reference noise | split-half reliability | ceiling and disattenuated value beside the observed (`bioinfo/reference-reliability`) |
| Composition (cell mixture, proliferation) | composition scores per contrast | covariate or matched reference |
| Direction (a reversed arm or factor order) | one known-direction feature per contrast | named contrasts, reference level set explicitly (`bioinfo/contrasts`) |
| Scale and mapping (log twice, probe-to-gene, organism) | value range and features in vs out per file | the load report (`bioinfo/datasets`) |
| A dominant feature family or group | rerun without it | frozen drop-family and leave-group-out sensitivities |
| Few clusters (2 studies) | studies per group | a frozen minimum; groups under it descriptive only |
| Bootstrap self-pairing | recompute with original ids | keep original study ids when pairing |
| Multiplicity and forking paths | amendment dates vs result dates | BH within declared families; one primary reference; post-hoc labelled |
| Declared vs run (fewer permutations than frozen) | outputs against the protocol | rerun at the declared numbers |

**Controls with their expected recovery.** Each positive control is marked whether this design can recover it,
with the reason (a design led by one data type cannot see what lives in another); only recoverable ones test the
pipeline. Negative controls are matched on what drives the statistic (size, degree, expression level). A failed
control check stops the analysis and is reported; it is never rescued by changing the rule.

A threat with no control is allowed, written as a limitation. Threats found later (a stage review, a step) are
added with the date.

## 3. At least two designs

From the data's shape (studies, contrasts per study, samples per arm, platforms, shared controls, a reference
with replicates or not), write **at least two designs that differ in structure**, not in one parameter. Axes:

- comparison space: feature by feature (a meta-analysis per feature) or whole profiles (similarity);
- model: pairwise statistics with permutation nulls, or a hierarchical model with study as a random effect;
- feature level: genes, gene sets, scores or learned components;
- reference use: direct, relative to the reference's own reliability, or none.

For each: the method pages in order with the protocol fields each needs; the resampling unit; the threats it
controls and those it leaves open; what a positive and a negative result would mean; feasibility (on this computer,
or `bioinfo/remote`; "a within-study null has almost no distinct permutations when most studies hold one group").
The plan's `result` shows them side by side (`design_options`, at most three, one line per cell); the researcher
picks, combines or asks for another, and `design.md` keeps the choice, the rejected options and why.

**Not a design:** every method run in sequence; the last project's design on a new question without this step; a
design chosen for its figure. **Check the chosen one:** the resampling unit equals the unit of evidence; every
cross-study comparison says how within-study and shared-control pairs are handled; a reference used as truth has
a reliability estimate or the reason it needs none; features that define a group or reference are removed before
comparing on features, or the reason they stay; multiplicity counts the confirmatory family of step 1.

**A score that chooses.** A design that ranks, filters or shortlists by a model-derived score (a predicted
confidence, effect, risk or clock value) first tests the score on public experimental ground truth
(`bioinfo/validity`), as its own step before any of the researcher's objects are scored.

**Replication.** A design that repeats an earlier result declares first what counts as recurring and the unit it is
counted in. Recurrence of a non-zero effect does not confirm the earlier magnitude; the earlier run is shown beside
the new ones, never pooled with them.

**Choosing among many candidates.** Selection is a gate of declared evidence lines (at least one for specificity
and one for support, each with its threshold), never a summed score: a sum rewards whatever is strong everywhere
(generic hubs) and lets the controls sink. A score may be reported as a summary column. The candidate pool is not
narrowed by a criterion a later line judges (a safety or essentiality concern is flagged there, not removed here),
and an expensive step runs on every gated candidate, budgeted for that, never on a fixed top-N.

**Pre-mortem, before the freeze.** For each rule, ask what would pass it wrongly: a frequency rule over small
denominators (require a minimum number profiled); a pairing rule with few pairs; a cohort mixing specimen types or
stages (pre-specify the covariate); a method that may not apply (declare now when it is skipped); a reference that
is not the right origin; a budget that cannot cover every gated candidate. Each answer is a protocol field or a
written limitation, so it does not become a post-hoc amendment.

## 4. Into the protocol

Every scientific choice is a field of `protocol.json` with no default: metric, null, resampling unit, feature-set
collection, thresholds, gates, minimum studies per group, number of permutations and bootstrap draws. A script that
finds a field missing stops with the remedy ("set `similarity.metric` in protocol.json"); defaults only for
engineering (seeds, file formats, chunk sizes). Each open threat gets one frozen sensitivity, reported beside the
primary result. The outputs follow the claim type, not what is easy to draw. Then `bioinfo/analyze` freezes.

## A worked example, labelled as one

A question about whether in-vitro models of a cell state agree with each other and with the state in tissue: unit
of evidence the study; designs considered were per-feature meta-analysis and whole-profile similarity with
study-aware nulls against a split-half-reliable tissue reference; the second was chosen because the claim was
about agreement of programmes, not single features. A question about one treatment's effect in one tissue would
have led to a per-feature design with no reference at all.
