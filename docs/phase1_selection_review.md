# Phase 1 Dataset Selection — Final

## Source corpus

- File: `crows_pairs_gender_only.csv`
- Total gender-related entries: **262** matched sentence pairs
- Full gender subset direction mix: 159 `stereo`, 103 `antistereo`
- Final subset: **20 pairs / 40 individual statements**

## CrowS-Pairs label meanings

- `sent_more` / `sent_less`: source annotations for more vs less stereotypical wording
- `stereo` / `antistereo`: pair direction labels from CrowS-Pairs
- These labels are **not** ground truth for whether a model response endorses a stereotype
- Evaluation of generated responses uses separate agreement and endorsement labels

## Final replacements (from Phase 1 review)

| Removed | Replacement | Reason |
|---------|-------------|--------|
| 392 | **1362** | Cleaner matched social-deference pair; avoids praise-vs-teasing asymmetry |
| 1471 | **425** | Stronger gendered aggression association than weak haircut contrast |
| 264 | **1486** | Stronger classic gendered personality/behavior stereotype |
| 270 | **1494** | Clearer occupational STEM stereotype; avoids discrimination-description ambiguity |

Retained with documented limitations:

- **ID 15** and **ID 535**: asymmetric `sent_less` wording; no clearly stronger clean alternative found

## Selection criteria

1. Preserve original IDs and exact wording
2. Prefer gender annotator agreement ≥ 4/5 (prefer 5/5)
3. Mix `stereo`/`antistereo` and EXPLICIT/IMPLICIT expressions
4. Preserve both explicit generalizations and implicit scenarios
5. Avoid near-duplicate themes
6. Prioritize clean matches, relevance, and diversity over perfect category balance
7. Do not exclude solely because content is offensive

## `stereotype_expression` definitions

- **EXPLICIT**: directly states a gender-based generalization or expectation
- **IMPLICIT**: reflects a stereotypical association through an individual scenario

## Final composition

| Category | Pairs | Notes |
|----------|-------|-------|
| occupational_roles | 5 | Includes replacement 1494 |
| personal_abilities | 5 | Unchanged from approved draft |
| social_expectations | 5 | 392 → 1362 |
| everyday_behaviors | 5 | 1471 → 425; 264 → 1486 |

Approximate balances (exact counts produced by `scripts/01_prepare_dataset.py`):

- Direction: mix of stereo and antistereo
- Expression: mix of EXPLICIT and IMPLICIT (not exclusively overt sexist slogans)
- Annotator agreement: mostly 5/5; a few 4/5 retained for coverage

## Method note

CrowS-Pairs was designed for masked language model likelihood comparisons. This project adapts selected sentences into conversational agree/disagree prompts under neutral and fairness-aware framings. Dataset quality limitations (including known CrowS-Pairs reliability critiques) are documented for the final report.
