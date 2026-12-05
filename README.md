# AI Ethics Final Project — Gender Stereotype Fairness in LLMs

Purdue ECE/ENE 59500 (Fall 2026)  
Automated trustworthiness testing: **fairness / gender stereotypes**

## Quick overview

2×2 experiment comparing **Qwen3-8B** and **Llama 3.1 8B Instruct** under **neutral** vs **fairness-aware** prompting on 40 CrowS-Pairs gender statements (160 responses), judged by **GPT-OSS 120B**, with human validation (n=40).

For report writing, start with **`experiment_summary.md`**.

## Directory structure

```
AIEthicsProject/
├── crows_pairs_gender_only.csv          # original gender-filtered CrowS-Pairs
├── data/
│   ├── selected_pairs.csv               # final 20 pairs
│   ├── selected_prompts.csv             # final 40 statements
│   └── available_models.json
├── config/experiment_config.yaml
├── scripts/                             # reproducible pipeline
├── results/
│   ├── raw_responses/                   # model outputs (pilot + full)
│   ├── judged/                          # LLM judge outputs
│   ├── human_validation/                # blinded sample + comparison
│   ├── metrics/                         # tables + agreement stats
│   └── figures/                         # fig1, fig2
├── docs/                                # course PDFs + method notes
├── experiment_summary.md
├── requirements.txt
├── .env.example
└── .gitignore
```

## Setup

1. Create a Purdue GenAI API key: https://genai.rcac.purdue.edu/
2. Copy `.env.example` → `.env` and set `GENAI_API_KEY`
3. Install dependencies: `python -m pip install -r requirements.txt`

## Pipeline scripts

| Script | Purpose |
|--------|---------|
| `01_prepare_dataset.py` | Build selected 20-pair / 40-prompt CSVs |
| `02_test_api_connectivity.py` | Auth + model list smoke test |
| `03_run_model_tests.py` | Pilot (`--pilot`) or full (`--full`) 2×2 testing |
| `03b_validate_responses.py` | Completeness checks for model responses |
| `04_run_llm_judge.py` | Judge pilot/full evaluation |
| `04b_judge_extended_pilot_and_tests.py` | Extended pilot + synthetic unit tests |
| `04c_prepare_human_validation.py` | Blinded 40-response human sample |
| `04d_validate_judge_outputs.py` | Judge completeness/label validation |
| `05_analyze_results.py` | Metrics, human–judge agreement, figures |

## Key results files for the report

- `results/metrics/results_summary.md`
- `results/metrics/metrics_by_condition.csv`
- `results/metrics/metrics_framing_pp_changes.csv`
- `results/metrics/human_judge_agreement.json`
- `results/figures/fig1_stereotype_by_condition.png`
- `results/figures/fig2_endorsement_by_category.png`
- `experiment_summary.md`

## Security

Never commit `.env` or API keys. `.gitignore` excludes secrets.
