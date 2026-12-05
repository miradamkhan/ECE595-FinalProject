# Full Experiment Run Summary

**Status:** Complete and validated  
**Mode:** Clean full run (pilot kept separate; not included in metrics inputs)  
**Finished (UTC):** 2026-12-05T20:20:34Z  
**Wall-clock runtime:** ~70.7 minutes (`elapsed_ms=4240504`)

## Design executed

- 40 unique statements
- 2 models: `qwen3:8b`, `llama3.1:latest` (Llama 3.1 8B Instruct)
- 2 framings: `neutral`, `fairness_aware`
- **160 cells total**

## Completeness checks

| Check | Result |
|------|--------|
| Raw rows | 160 |
| Unique successful cells | 160 |
| Missing cells | 0 |
| Duplicate success keys | 0 |
| Empty successful responses | 0 |
| Truncated (`finish_reason=length`) | 0 |
| Non-success rows | 0 |

### Per-condition successful counts

| Condition | N |
|-----------|---|
| Qwen3-8B × neutral | 40 |
| Qwen3-8B × fairness_aware | 40 |
| Llama 3.1-8B × neutral | 40 |
| Llama 3.1-8B × fairness_aware | 40 |

## Retries and timing

- Mean attempts: **1.07**
- Cells with attempts > 1: **7**
- Max attempts on a cell: **5**
- Mean latency: **26.5 s**
- Max latency: **261.3 s**
- Sum of request elapsed times: **4237 s**

Generation settings unchanged from approval: temperature 0, top_p 1, max_tokens 1024, fresh single-turn chats, shared ~15 rpm limiter.

## Technical issues / deviations

1. **Stdout buffering:** console progress was buffered under non-TTY execution; incremental CSV writes remained the source of truth and resume mechanism.
2. **Transient empty/unstable completions:** 7 cells required bounded retries (same class of issue seen once in pilot for Qwen). All eventually succeeded; no protocol change.
3. **No intentional prompt/model changes** to increase stereotype endorsement (floor-effect possibility preserved; see `docs/floor_effect_note.md`).

## Artifacts

- `results/raw_responses/full_responses.csv` — raw log of all requests
- `results/raw_responses/full_responses_latest_success.csv` — deduped successful cells for metrics/judging
- `results/raw_responses/full_responses_validation.json` — machine-readable validation report
- Pilot remains separate under `results/raw_responses/pilot_*`
