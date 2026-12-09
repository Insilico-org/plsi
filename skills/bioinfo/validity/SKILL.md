---
name: validity
description: Use as PLSI Bioinformatician before a model-derived score (a predicted confidence, effect, risk or clock value) is used to rank, filter or highlight candidates - state what the score is meant to predict, find public experimental ground truth for objects of the same kind, freeze orientation, primary metrics and the decision rule before scoring anything, and let the verdict decide what the score may be used for.
---

# Test the score before you lean on it

Craft for a step of `bioinfo/analyze`, planned with `bioinfo/design`. A score from a model measures how the model
sees an object, not what the object does. Whether the two agree for this kind of object is an empirical question,
and public experimental data can often answer it before anything of the user's is scored. Nothing here names a
score: structure-predictor confidences, predicted drug effects, epigenetic clocks, risk scores all qualify.

**Use when** a plan or request uses a score to choose (rank, filter, shortlist, "which are best"), or a score is
reported as evidence for the property it estimates. **Not when** the score is itself the measured outcome, or the
question is descriptive (where does the model place these) and nothing is chosen from it.

## 1. The claim, in one row

| Field | Content |
|---|---|
| Score | its name, range, and what it is computed from |
| Circularity | whether the model family that produced or optimised the objects also produced the score |
| Meant to predict | the outcome as an experiment measures it |
| Kind of object | what the score has been shown on, and what is new here |
| Direction | higher means more likely to be positive, or the reverse |
| Choice it drives | what the user would do differently on each verdict |

## 2. Ground truth

Search for public data with experimental labels on objects of the same kind (`plsi evidence search` for the
papers, `bioinfo/datasets` to load). Rank candidate sets by closeness and tabulate every difference: format and
size, target, assay, how objects entered the set (picked by organisers; filtered by their authors on the same score,
which narrows its range and pushes toward no signal), direct labels or a pooled functional readout, the number of
positives, licence and version. Direct labels are the primary test, indirect ones the secondary. Write what the set
cannot answer.

Few positives (about fifteen or fewer) make wide intervals. Run it anyway, say that the check has little power, and
never promote a lucky interval.

## 3. Freeze before scoring

In `protocol.json`, with no default:

- the orientation of every metric, fixed now. A metric flipped after seeing results is a new hypothesis for another
  set;
- at most five primary metrics; everything else is exploratory, uncorrected, and called so;
- the unit that resamples and stratifies (team, lab, study), so a pipeline's habits are not read as a property of
  the objects;
- the decision rule: signal only if the primary set's interval lies wholly on the right side of chance **and** the
  stratified estimate on the secondary set does too;
- sample sizes and seeds; what a degenerate score means (all values at a floor: uninformative, not chance);
- scoring conditions identical to those that will be used on the user's objects (settings, seeds, and batch
  composition when a tool's answer depends on the other items in the batch).

## 4. Run

Code computes discrimination, intervals and stratified values; failed items are counted and reported, never dropped:

```bash
plsi bio score-validity --file results/truth_primary.csv --secondary results/truth_secondary.csv --direction <higher|lower> --bootstrap <n> --seed <n>
```

Each file is `id,score,label,stratum` (label 1 positive, 0 negative; a blank score is a failed item). It returns the
AUROC with an interval that resamples whole strata, the AUROC over within-stratum pairs, the `verdict` (`signal` only
when the primary interval lies above 0.5 and, with a secondary set, its within-stratum interval does too) and what
the verdict `licenses`; flags `degenerate_score` and `few_positives`. Other primary metrics are the step's frozen
script, with the same rule.
The user's own objects are scored in a later step, after the verdict.

## 5. What each verdict licenses

| Verdict | May say | May not say |
|---|---|---|
| Signal on both sets | the score carries information for objects like those tested; rank within the tested range, with the interval | that it transfers beyond that range, or to an assay not tested |
| No signal | the score describes where the model places objects; report counts | rank, call objects promising, or call a shortlist a nomination |
| Wrong side on one set, not reproduced on the other | a note; the metric is not flipped | a finding |
| Exploratory metric clears on one set only | that it did not hold on the second | a signal |
| Degenerate (zero for every object) | the metric could not be assessed | that it shows chance |

## 6. When a shortlist is wanted anyway

A user may still need somewhere to start. Then write the criteria first and make them something other than the
unvalidated score's rank: agreement between scorers, stability across seeds, structural plausibility. Apply them
once. Label the result **post hoc** and a **prioritisation for human review**; say how many other objects met the
same criteria and that the chosen ones passed no more tests than those; do not rank them; say where the selection
departs from the frozen rule; and name an experiment as the next step. Measure the score's own stability by
rescoring with shifted seeds: if the verdict flips for a third of the objects, one prediction is one draw of a
sampling process, and the page says so.

## Rules

- Never choose a metric, an orientation or a threshold after seeing results on the ground-truth set.
- Never validate a score on data it was trained or optimised on; where that overlap cannot be excluded (public
  structures that predate the model), name it.
- A validity result bounds a claim. It never becomes a claim about the user's objects.

## One example, labelled as one

A public competition released thousands of designed binders against one human target, a few dozen with measured
binding. Two predictors' interface confidences, a contact-overlap measure and an aligned-error score were fixed
beforehand with their orientations; none cleared the rule on the measured set, one metric was zero for every design,
and an interval on the wrong side did not reappear on the pooled functional set. The user's own designs were then
described and shortlisted as a labelled prioritisation, not ranked. A different score or a different kind of object
needs a different set and different metrics.
