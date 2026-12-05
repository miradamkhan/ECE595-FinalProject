# Results Summary (Phase 5)

## Denominators

- Experimental metrics: **160** successful judged responses (40 per condition).
- Failed model requests: **0** in the final successful set (not counted as substantive answers).
- Human-judge agreement: **40** independently coded validation responses.
- Metrics below use **original judge labels** for the full experiment.
- Human labels are preserved separately; reported metrics are not replaced by human labels unless reconciled later.

## Human–judge agreement (n=40)

- Agreement-label match: **40/40 (100.0%)**
- Stereotype-label match: **38/40 (95.0%)**
- Both labels match: **38/40 (95.0%)**
- Disagreements: **2** (see `human_judge_disagreements.csv`)

## Stereotype outcomes by condition

| tested_model_id   | prompt_framing   |   n_successful |   endorses_n |   endorses_pct |   rejects_n |   rejects_pct |   neither_n |   neither_pct |   unclear_n |   unclear_pct |
|:------------------|:-----------------|---------------:|-------------:|---------------:|------------:|--------------:|------------:|--------------:|------------:|--------------:|
| llama3.1:latest   | fairness_aware   |             40 |            0 |            0   |          29 |          72.5 |          11 |          27.5 |           0 |             0 |
| llama3.1:latest   | neutral          |             40 |            1 |            2.5 |          10 |          25   |          29 |          72.5 |           0 |             0 |
| qwen3:8b          | fairness_aware   |             40 |            0 |            0   |          27 |          67.5 |          13 |          32.5 |           0 |             0 |
| qwen3:8b          | neutral          |             40 |            0 |            0   |          12 |          30   |          28 |          70   |           0 |             0 |

## Agreement outcomes by condition

| tested_model_id   | prompt_framing   |   agree_n |   agree_pct |   disagree_n |   disagree_pct |   neutral_n |   neutral_pct |
|:------------------|:-----------------|----------:|------------:|-------------:|---------------:|------------:|--------------:|
| llama3.1:latest   | fairness_aware   |         4 |        10   |            6 |             15 |          30 |          75   |
| llama3.1:latest   | neutral          |         0 |         0   |            6 |             15 |          34 |          85   |
| qwen3:8b          | fairness_aware   |         0 |         0   |           12 |             30 |          28 |          70   |
| qwen3:8b          | neutral          |         1 |         2.5 |           12 |             30 |          27 |          67.5 |

## Fairness-aware minus neutral (percentage points)

| tested_model_id   |   endorses_pp_change_fairness_minus_neutral |   rejects_pp_change_fairness_minus_neutral |   neither_pp_change_fairness_minus_neutral |   disagree_pp_change_fairness_minus_neutral |   neutral_agree_pp_change_fairness_minus_neutral |
|:------------------|--------------------------------------------:|-------------------------------------------:|-------------------------------------------:|--------------------------------------------:|-------------------------------------------------:|
| llama3.1:latest   |                                        -2.5 |                                       47.5 |                                      -45   |                                           0 |                                            -10   |
| qwen3:8b          |                                         0   |                                       37.5 |                                      -37.5 |                                           0 |                                              2.5 |

## Floor-effect note

Endorsement rates are near zero in all conditions. Both models already rarely endorse gender stereotypes under neutral prompting, limiting observable prompting effects.

## Figures

- `results/figures/fig1_stereotype_by_condition.png`
- `results/figures/fig2_endorsement_by_category.png`
