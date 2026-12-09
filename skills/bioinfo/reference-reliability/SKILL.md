---
name: reference-reliability
description: Use as PLSI Bioinformatician on demand, when groups are compared with a reference profile (tissue state, gold-standard perturbation, patient signature) - estimate how reliable the reference is from independent halves, turn that into a ceiling and a disattenuated similarity, test against a feature-permutation null, remove label-defining features on both sides, and classify features as concordant, discordant or one-sided.
---

# Comparing with a reference, and knowing how good the reference is

Craft for one step of `bioinfo/analyze`. A low similarity to a reference means either real difference or a noisy
reference. This page separates the two. The reference is whatever the protocol defines; nothing here assumes tissue.

## Build the reference so it can be split

- The reference is a contrast like any other (e.g. cells meeting a frozen rule versus matched cells not meeting it,
  pseudobulked per donor or pool). The defining rule is frozen in the protocol and written as code.
- A coverage gate (minimum features detected) is a protocol field; a reference that fails it is excluded and named
  in Methods, not reported as a sensitivity result.
- Split the independent units (donors, pools) into halves many times; compute the reference profile in each half.

## Reliability and ceiling

- `r_half`: similarity between halves, median and range over splits.
- Spearman–Brown: full-reference reliability `2r/(1+r)`.
- Ceiling for a group: `sqrt(rel_reference × rel_group)`, the group's reliability from its own cross-study
  coherence. A disattenuated similarity is observed / ceiling; report both, never only the corrected one.

## Circularity guard

Features used to define the reference (marker genes, signature scores) and features used to define the groups are
removed from both profiles before comparison. Report the result with and without them.

## Nulls

- Feature-permutation null: shuffle feature labels of the reference profile (frozen number of permutations; rerun
  if fewer were run than declared).
- Which group is closest: bootstrap studies and report how often each group ranks first; a "best" group is claimed
  only if it wins in a clear majority (threshold frozen).

## Feature classes

Per feature: group consensus call (study-bootstrap interval excludes 0) and reference call (adjusted p below the
frozen threshold **and** sign stable across halves above the frozen fraction). Classes: concordant, discordant,
group-only, reference-only, neither. Report counts and the list; the classes describe where the gap is, and the
thresholds behind them are protocol fields.

## Traps

- Correcting by a ceiling estimated on the same data that produced the result without saying so.
- Reporting several references and highlighting the closest (choose one primary reference in the protocol).
- A dominant feature family carrying all of the similarity; remove it as a sensitivity.

## The command

```bash
plsi bio reference --contrasts data/meta/contrasts.tsv --profiles results/profiles.csv --reference results/reference.csv --halves results/reference_halves.csv --metric <spearman|pearson> --permutations <n> --bootstrap <n> --seed <n> --win-share <share> [--drop <defining_features.txt>]
```

`reference.csv` is `feature,value`; `reference_halves.csv` is `split,feature,a,b`, one reference profile per half
per split, computed by the step's frozen script. Per group it returns the similarity (study means, then their
mean), its study-bootstrap interval, the feature-permutation p, `closest_share`, the group's reliability (its mean
cross-study same-group similarity), the ceiling and the disattenuated value; `closest` is named only at
`--win-share` or above. The circularity guard is `--drop` with the defining features, run with and without.
Feature classes are the step's own script, their thresholds frozen.
