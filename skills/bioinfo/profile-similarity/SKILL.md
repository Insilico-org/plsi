---
name: profile-similarity
description: Use as PLSI Bioinformatician on demand, when the question is whether groups of contrasts from different studies agree - compare whole effect profiles by a frozen similarity metric, restrict pairs to those that are independent, test same-group against cross-group similarity with free and within-study permutation nulls, put study-bootstrap intervals on every number, and read the result without mistaking shared study or shared control for shared biology.
---

# Agreement of effect profiles across studies

Craft for one step of `bioinfo/analyze`. Input: one profile per contrast (pathway enrichment scores, gene t
statistics or scores), the contrast table, and a protocol that fixes the metric, pair filters, nulls and
resampling unit. This page is one possible design for an agreement claim, not the default; `bioinfo/design`
decides whether it fits.

## The statistic

- Similarity between two contrasts: a frozen metric over a frozen feature set (rank correlation of profiles is
  robust to platform scale; say why if another is used).
- **Pair filter**: only pairs from different studies, and not sharing a control arm. Within-study and
  shared-control pairs carry batch and control noise that looks like agreement. Report how many pairs each
  filter removed.
- **D** = mean similarity of same-group pairs minus mean of cross-group pairs, over the filtered pairs. Globally
  (all groups) and per pair of groups (group A versus B: A–A and B–B pairs against A–B pairs).
- **Shared core**: the mean cross-group similarity itself; high D with a high core means groups share a programme
  and differ on top of it.

## Nulls and intervals

| Null | Shuffles | Answers |
|---|---|---|
| free | group labels across all contrasts | is there any group structure? |
| within-study | labels only inside each study | is it more than study composition? needs studies with ≥2 groups; say how many permutations are distinct |
| study bootstrap | resample studies with replacement, keep original study ids so copies are never paired | interval for D, the core, each group mean |

Benjamini-Hochberg across the pairwise family. A frozen call rule, e.g. "different" only when the free q < 0.05
**and** the bootstrap interval excludes 0; report within-study q beside it.

## Traps

- Bootstrap copies of the same study paired with each other give similarity 1 and inflate agreement.
- Groups concentrated in one or two studies: the interval is meaningless; mark them descriptive (minimum studies
  is a protocol field).
- One dominant group (many studies, strong effect) drives the global D; report D without it.
- One dominant feature family drives similarity; rerun without it as a frozen sensitivity.
- Weighting: average within study first, then across studies, so a study with 12 contrasts does not count 12 times.

## Outputs

Similarity matrix (with excluded cells marked, never coloured as values), D with interval and both p values,
pairwise table with q values and call, per-group coherence, the shared core, sensitivities.

## The command

Code computes D, the core, both nulls, the study bootstrap, the pairwise BH and the call; every argument comes
from `protocol.json` (no defaults):

```bash
plsi bio similarity --contrasts data/meta/contrasts.tsv --profiles results/profiles.csv --metric <spearman|pearson> --permutations <n> --bootstrap <n> --seed <n> --min-studies <n> [--alpha <a>] [--drop <features.txt>]
```

The profile table is wide (`feature`, then one column per accepted `contrast_id`). It returns `pairs_removed`
(within-study, shared-control), `global` (D, its interval, free and within-study p, the core, D without each group),
`pairwise` (D, interval, p and q, `different`), `groups` (coherence), and flags: `few_clusters` (descriptive
groups, left out of the pairwise tests) and `few_permutations` (the within-study null has fewer distinct
relabellings than asked for: say how many). A frozen sensitivity is the same command with `--drop`. Its average
is over pairs; a study with many contrasts is down-weighted in the bootstrap, not the point estimate: say so.
