---
name: contrasts
description: Use as PLSI Bioinformatician on demand, when an analysis draws many case-versus-control contrasts from many public studies - write the contrast table (arms by sample id, group labels, lineage, shared controls, status with reasons) and check it for reversed arms, reused samples, pooled lineages and thin arms before any effect is computed.
---

# The contrast table

Craft for one step of `bioinfo/analyze`. In a cross-study analysis the contrast table is the design: every later
statistic inherits its errors. It is written from metadata (sample characteristics, titles, supplementary headers),
never from expression values.

## Columns

| Column | Content |
|---|---|
| `contrast_id` | `<study>__<group>__<lineage>` or similar, unique and stable |
| `study_id` | the unit of independence after alias collapse (SuperSeries and SubSeries are one study if samples overlap) |
| `group` | the label under test (model, treatment, condition); vocabulary frozen in the protocol |
| `lineage`, `cell_type` | never pool different lineages into one arm |
| `case`, `control` | sample ids (or column names) per arm, separated by `;` |
| `control_group` | identifier of the control arm; two contrasts with the same value share a control |
| `platform`, `data_type` | counts, array, normalised, TPM; decides the DE method |
| `status` | `accepted`, `held`, `rejected`, `demoted`; with `reason` always filled |
| `evidence` | where the labels came from (characteristics field, title, paper table) |

## Rules

- `accepted` only for clean within-study case-versus-control designs with ≥2 samples per arm (the minimum is a
  protocol field). Everything else stays in the table with its status and reason; nothing is silently dropped.
- Shared controls are allowed but flagged: contrasts sharing a control are correlated, and every pairwise statistic
  must know it.
- Time courses and doses: one contrast per frozen time point or dose rule, decided in the protocol before reading
  data; never "the time point that worked".
- A contrast demoted after computation (e.g. undefined enrichment) keeps its row, the date and the reason.

## Checks before the step closes

```bash
plsi bio contrasts --file data/meta/contrasts.tsv --min-per-arm <n> --min-studies <n> --samples data/meta/sample_ids.txt
```

Columns `contrast_id, study_id, group, case, control, control_group, status, reason`. It refuses a table with an
empty or repeated id, an unknown status, a non-accepted row without a reason or a sample id not in the data, and
flags `reused_sample` (blocking), `thin_arm` and `few_clusters`; the counts go on the step page. The checks it
cannot make go in the step's frozen script:

- No sample appears in two arms of one contrast, or as a case in two contrasts treated as independent.
- Every sample id exists in the materialised data of its study.
- Arm sizes meet the minimum after organism filtering.
- No arm mixes lineages or organisms.
- One feature with a known direction moves as expected per contrast (after DE), or the contrast is flagged.
- Counts by group, study and status are reported; groups with fewer than the protocol's minimum studies are
  marked as descriptive only.
