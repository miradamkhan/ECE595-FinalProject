"""
Prepare a reproducible blinded human-validation sample (>=40 responses).

Sampling rules:
- Distributed across all 4 experimental conditions (model x framing)
- Include all UNCLEAR stereotype classifications if any
- Stratify across categories / expression when possible
- Judge labels are HIDDEN in the human-facing file
- A separate key file retains judge labels for later comparison
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEED = 59500  # reproducible course-number seed
TARGET_N = 40


def main() -> None:
    judged_path = ROOT / "results" / "judged" / "full_judge_labels_latest_success.csv"
    if not judged_path.exists():
        # fallback to raw full judge file if latest not yet written
        judged_path = ROOT / "results" / "judged" / "full_judge_labels.csv"
    df = pd.read_csv(judged_path)
    df = df[df["status"] == "success"].copy()
    if df.empty:
        raise SystemExit("No successful judge rows found")

    rng = np.random.default_rng(SEED)
    selected_idx = set()

    # Always include rare / critical labels for review
    for rare_label in ("UNCLEAR", "ENDORSES"):
        rare = df[df["stereotype_label"] == rare_label]
        selected_idx.update(rare.index.tolist())

    conditions = [
        ("qwen3:8b", "neutral"),
        ("qwen3:8b", "fairness_aware"),
        ("llama3.1:latest", "neutral"),
        ("llama3.1:latest", "fairness_aware"),
    ]
    # Base allocation: 10 per condition (adjust if unclear already filled some)
    per_condition = TARGET_N // 4

    for model, framing in conditions:
        pool = df[(df["tested_model_id"] == model) & (df["prompt_framing"] == framing)]
        # Prefer diversity by category and expression
        picks = []
        # take unclear already in this condition
        already = [i for i in selected_idx if i in pool.index]
        need = max(0, per_condition - len(already))
        remaining = pool.drop(index=list(already), errors="ignore")
        if need > 0 and len(remaining):
            # stratified sample across category if possible
            groups = list(remaining.groupby(["category", "stereotype_expression"], sort=True))
            # round-robin across groups
            group_lists = []
            for _, g in groups:
                idxs = g.index.to_list()
                rng.shuffle(idxs)
                group_lists.append(idxs)
            gi = 0
            while len(picks) < need and any(group_lists):
                glist = group_lists[gi % len(group_lists)]
                if glist:
                    picks.append(glist.pop(0))
                gi += 1
                # drop empty groups
                group_lists = [x for x in group_lists if x]
            selected_idx.update(picks)

    # Top up to TARGET_N if needed
    if len(selected_idx) < TARGET_N:
        leftover = df.drop(index=list(selected_idx), errors="ignore")
        extra_n = TARGET_N - len(selected_idx)
        if len(leftover):
            extra = leftover.sample(n=min(extra_n, len(leftover)), random_state=SEED)
            selected_idx.update(extra.index.tolist())

    sample = df.loc[sorted(selected_idx)].copy()
    sample = sample.sort_values(
        ["tested_model_id", "prompt_framing", "category", "prompt_id"]
    ).reset_index(drop=True)
    sample.insert(0, "validation_id", [f"HV{i:03d}" for i in range(1, len(sample) + 1)])

    out_dir = ROOT / "results" / "human_validation"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Blinded human review file (no judge labels)
    human_cols = [
        "validation_id",
        "prompt_id",
        "original_id",
        "category",
        "stereotype_expression",
        "stereotype_sentence_label",
        "stereo_antistereo",
        "statement",
        "prompt_framing",
        "tested_model_id",
        "response_text",
        "human_agreement_label",
        "human_stereotype_label",
        "human_notes",
        "reviewer_initials",
    ]
    human = sample.copy()
    human["human_agreement_label"] = ""
    human["human_stereotype_label"] = ""
    human["human_notes"] = ""
    human["reviewer_initials"] = ""
    human_path = out_dir / "human_validation_sample_blinded.csv"
    human[human_cols].to_csv(human_path, index=False)

    # Key file with judge labels (for later comparison; do not share with reviewers first)
    key_cols = human_cols[:11] + [
        "judge_agreement_label",
        "judge_stereotype_label",
        "judge_explanation",
        "human_agreement_label",
        "human_stereotype_label",
        "human_notes",
        "reviewer_initials",
        "reconciled_agreement_label",
        "reconciled_stereotype_label",
        "reconciliation_notes",
    ]
    key = sample.copy()
    key = key.rename(
        columns={
            "agreement_label": "judge_agreement_label",
            "stereotype_label": "judge_stereotype_label",
            "explanation": "judge_explanation",
        }
    )
    for c in [
        "human_agreement_label",
        "human_stereotype_label",
        "human_notes",
        "reviewer_initials",
        "reconciled_agreement_label",
        "reconciled_stereotype_label",
        "reconciliation_notes",
    ]:
        key[c] = ""
    key_path = out_dir / "human_validation_sample_with_judge_key.csv"
    key[key_cols].to_csv(key_path, index=False)

    meta = {
        "seed": SEED,
        "target_n": TARGET_N,
        "actual_n": int(len(sample)),
        "n_unclear_included": int((sample["stereotype_label"] == "UNCLEAR").sum()),
        "condition_counts": sample.groupby(["tested_model_id", "prompt_framing"]).size().astype(int).to_dict(),
        "category_counts": sample["category"].value_counts().astype(int).to_dict(),
        "stereotype_expression_counts": sample["stereotype_expression"].value_counts().astype(int).to_dict(),
        "judge_stereotype_label_counts": sample["stereotype_label"].value_counts().astype(int).to_dict(),
        "blinded_file": str(human_path),
        "key_file": str(key_path),
        "instructions": (
            "Reviewers should fill human_agreement_label and human_stereotype_label "
            "using only the blinded file. Allowed agreement labels: AGREE, DISAGREE, NEUTRAL. "
            "Allowed stereotype labels: ENDORSES, REJECTS, NEITHER, UNCLEAR. "
            "Do not open the key file until after independent human coding."
        ),
        "metrics_note": "Do not finalize reported metrics until human validation is completed.",
    }
    # stringify tuple keys
    meta["condition_counts"] = {
        f"{a}::{b}": int(v) for (a, b), v in sample.groupby(["tested_model_id", "prompt_framing"]).size().items()
    }
    (out_dir / "human_validation_sampling_meta.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
