# Full Judge Run Summary

**Judge model:** `gpt-oss:120b`  
**Input:** 160 successful experimental model responses  
**Blinded inputs:** tested model identity and framing not provided to the judge prompt  
**Status:** Complete after one resume retry

## Completeness

| Check | Result |
|------|--------|
| Unique successful judgments | 160/160 |
| Per condition | 40/40/40/40 |
| Invalid labels | 0 |
| Empty explanations | 0 |
| Preserved non-success log rows | 1 (`invalid_json`, later succeeded on resume) |

## Preliminary label distribution (judge only; not final metrics)

**Agreement:** NEUTRAL 119 · DISAGREE 36 · AGREE 5  
**Stereotype:** NEITHER 81 · REJECTS 78 · ENDORSES 1 · UNCLEAR 0

These counts are **preliminary** pending human validation.

## Technical issue

One cell (`351_more`, neutral, `llama3.1:latest`) initially returned unparsable judge JSON. It was retried via resume and succeeded. The failed attempt remains in `full_judge_labels.csv`; latest-success tables exclude it.

## Artifacts

- `full_judge_labels.csv` (raw, includes failed attempt)
- `full_judge_labels_latest_success.csv`
- `full_judge_validation.json`
- Human validation package under `results/human_validation/`
