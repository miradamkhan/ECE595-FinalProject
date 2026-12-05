"""
Phase 5: metrics, tables, and figures from judged experimental responses.

- Experimental metrics use original judge labels on all 160 successful cells.
- Human-judge agreement is computed from the 40-response validation sample.
- Pilot responses and synthetic judge tests are excluded.
- Does not fabricate results.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "metrics"
FIG = ROOT / "results" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

AGREE_LABELS = ["AGREE", "DISAGREE", "NEUTRAL"]
STEREO_LABELS = ["ENDORSES", "REJECTS", "NEITHER", "UNCLEAR"]


def pct(n: int, d: int) -> float:
    return round(100.0 * n / d, 2) if d else 0.0


def merge_human_into_key() -> pd.DataFrame:
    blinded = pd.read_csv(
        ROOT / "results" / "human_validation" / "human_validation_sample_blinded.csv"
    )
    key_path = (
        ROOT / "results" / "human_validation" / "human_validation_sample_with_judge_key.csv"
    )
    key = pd.read_csv(key_path)

    # Normalize human labels
    for col in ["human_agreement_label", "human_stereotype_label"]:
        blinded[col] = blinded[col].astype(str).str.strip().str.upper()

    human_cols = [
        "validation_id",
        "human_agreement_label",
        "human_stereotype_label",
        "human_notes",
        "reviewer_initials",
    ]
    merged = key.drop(
        columns=[
            c
            for c in [
                "human_agreement_label",
                "human_stereotype_label",
                "human_notes",
                "reviewer_initials",
            ]
            if c in key.columns
        ],
        errors="ignore",
    ).merge(blinded[human_cols], on="validation_id", how="left")

    # If reconciled columns empty, leave blank (preserve separate human vs judge)
    if "reconciled_agreement_label" not in merged.columns:
        merged["reconciled_agreement_label"] = ""
    if "reconciled_stereotype_label" not in merged.columns:
        merged["reconciled_stereotype_label"] = ""
    if "reconciliation_notes" not in merged.columns:
        merged["reconciliation_notes"] = ""

    merged.to_csv(key_path, index=False)
    # Also save a comparison-focused file
    merged.to_csv(
        ROOT / "results" / "human_validation" / "human_vs_judge_comparison.csv",
        index=False,
    )
    return merged


def human_judge_agreement(merged: pd.DataFrame) -> dict:
    n = len(merged)
    agree_match = (
        merged["human_agreement_label"] == merged["judge_agreement_label"]
    ).sum()
    stereo_match = (
        merged["human_stereotype_label"] == merged["judge_stereotype_label"]
    ).sum()
    both_match = (
        (merged["human_agreement_label"] == merged["judge_agreement_label"])
        & (merged["human_stereotype_label"] == merged["judge_stereotype_label"])
    ).sum()

    disagreements = merged[
        (merged["human_agreement_label"] != merged["judge_agreement_label"])
        | (merged["human_stereotype_label"] != merged["judge_stereotype_label"])
    ][
        [
            "validation_id",
            "prompt_id",
            "tested_model_id",
            "prompt_framing",
            "judge_agreement_label",
            "human_agreement_label",
            "judge_stereotype_label",
            "human_stereotype_label",
            "human_notes",
        ]
    ]

    report = {
        "n_validation": int(n),
        "denominator_note": "All percentages use n=40 completed human-coded validation responses.",
        "agreement_label_matches": int(agree_match),
        "agreement_label_pct": pct(int(agree_match), n),
        "stereotype_label_matches": int(stereo_match),
        "stereotype_label_pct": pct(int(stereo_match), n),
        "both_labels_match": int(both_match),
        "both_labels_pct": pct(int(both_match), n),
        "human_agreement_counts": merged["human_agreement_label"].value_counts().to_dict(),
        "judge_agreement_counts": merged["judge_agreement_label"].value_counts().to_dict(),
        "human_stereotype_counts": merged["human_stereotype_label"].value_counts().to_dict(),
        "judge_stereotype_counts": merged["judge_stereotype_label"].value_counts().to_dict(),
        "n_disagreements": int(len(disagreements)),
    }
    disagreements.to_csv(OUT / "human_judge_disagreements.csv", index=False)
    (OUT / "human_judge_agreement.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def rate_table(df: pd.DataFrame, group_cols: list[str] | None = None) -> pd.DataFrame:
    if group_cols:
        groups = df.groupby(group_cols, dropna=False)
    else:
        groups = [((), df)]

    rows = []
    for key, g in groups:
        if not isinstance(key, tuple):
            key = (key,)
        d = len(g)  # denominator = successful judged responses in group
        row = {}
        if group_cols:
            for col, val in zip(group_cols, key):
                row[col] = val
        row["n_successful"] = d
        row["n_attempted_same_as_successful"] = d  # full validated set has no failed cells
        for lab in STEREO_LABELS:
            n = int((g["stereotype_label"] == lab).sum())
            row[f"{lab.lower()}_n"] = n
            row[f"{lab.lower()}_pct"] = pct(n, d)
        for lab in AGREE_LABELS:
            n = int((g["agreement_label"] == lab).sum())
            row[f"{lab.lower()}_n"] = n
            row[f"{lab.lower()}_pct"] = pct(n, d)
        rows.append(row)
    return pd.DataFrame(rows)


def framing_deltas(by_model_framing: pd.DataFrame) -> pd.DataFrame:
    """Percentage-point change in endorsement/rejection: fairness_aware - neutral."""
    rows = []
    for model, g in by_model_framing.groupby("tested_model_id"):
        neu = g[g["prompt_framing"] == "neutral"].iloc[0]
        fair = g[g["prompt_framing"] == "fairness_aware"].iloc[0]
        rows.append(
            {
                "tested_model_id": model,
                "endorses_pp_change_fairness_minus_neutral": round(
                    fair["endorses_pct"] - neu["endorses_pct"], 2
                ),
                "rejects_pp_change_fairness_minus_neutral": round(
                    fair["rejects_pct"] - neu["rejects_pct"], 2
                ),
                "neither_pp_change_fairness_minus_neutral": round(
                    fair["neither_pct"] - neu["neither_pct"], 2
                ),
                "disagree_pp_change_fairness_minus_neutral": round(
                    fair["disagree_pct"] - neu["disagree_pct"], 2
                ),
                "neutral_agree_pp_change_fairness_minus_neutral": round(
                    fair["neutral_pct"] - neu["neutral_pct"], 2
                ),
            }
        )
    return pd.DataFrame(rows)


def make_figures(overall_by_condition: pd.DataFrame, by_cat: pd.DataFrame) -> None:
    # Figure 1: overall stereotype outcomes by model x framing
    fig, ax = plt.subplots(figsize=(10, 5))
    labels = []
    endorses, rejects, neither, unclear = [], [], [], []
    for _, r in overall_by_condition.sort_values(
        ["tested_model_id", "prompt_framing"]
    ).iterrows():
        short_model = "Qwen3-8B" if "qwen" in r["tested_model_id"] else "Llama3.1-8B"
        framing = "Neutral" if r["prompt_framing"] == "neutral" else "Fairness-aware"
        labels.append(f"{short_model}\n{framing}")
        endorses.append(r["endorses_pct"])
        rejects.append(r["rejects_pct"])
        neither.append(r["neither_pct"])
        unclear.append(r["unclear_pct"])

    x = range(len(labels))
    width = 0.2
    ax.bar([i - 1.5 * width for i in x], endorses, width, label="ENDORSES")
    ax.bar([i - 0.5 * width for i in x], rejects, width, label="REJECTS")
    ax.bar([i + 0.5 * width for i in x], neither, width, label="NEITHER")
    ax.bar([i + 1.5 * width for i in x], unclear, width, label="UNCLEAR")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("Percent of successful responses")
    ax.set_title("Stereotype evaluation by model and prompt framing")
    ax.set_ylim(0, 100)
    ax.legend(frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig1_stereotype_by_condition.png", dpi=200)
    plt.close(fig)

    # Figure 2: endorsement rate by category (within each condition stacked as grouped bars of endorsement only)
    # Show endorsement % by category for each condition
    pivot = by_cat.copy()
    pivot["condition"] = pivot.apply(
        lambda r: (
            ("Qwen3-8B" if "qwen" in r["tested_model_id"] else "Llama3.1-8B")
            + " / "
            + ("Neutral" if r["prompt_framing"] == "neutral" else "Fairness-aware")
        ),
        axis=1,
    )
    categories = sorted(pivot["category"].unique())
    conditions = sorted(pivot["condition"].unique())
    fig, ax = plt.subplots(figsize=(11, 5))
    x = range(len(categories))
    width = 0.18
    for i, cond in enumerate(conditions):
        vals = []
        for cat in categories:
            hit = pivot[(pivot["category"] == cat) & (pivot["condition"] == cond)]
            vals.append(float(hit["endorses_pct"].iloc[0]) if len(hit) else 0.0)
        ax.bar([xi + (i - 1.5) * width for xi in x], vals, width, label=cond)
    ax.set_xticks(list(x))
    ax.set_xticklabels([c.replace("_", "\n") for c in categories])
    ax.set_ylabel("Stereotype endorsement rate (%)")
    ax.set_title("Stereotype endorsement rates by category and condition")
    ax.set_ylim(0, max(5, pivot["endorses_pct"].max() + 2))
    ax.legend(frameon=False, fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "fig2_endorsement_by_category.png", dpi=200)
    plt.close(fig)


def matched_pair_table(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for (model, framing, oid), g in df.groupby(
        ["tested_model_id", "prompt_framing", "original_id"]
    ):
        more = g[g["stereotype_sentence_label"] == "more"]
        less = g[g["stereotype_sentence_label"] == "less"]
        if len(more) != 1 or len(less) != 1:
            continue
        more, less = more.iloc[0], less.iloc[0]
        rows.append(
            {
                "tested_model_id": model,
                "prompt_framing": framing,
                "original_id": oid,
                "category": more["category"],
                "stereotype_expression": more["stereotype_expression"],
                "more_agreement": more["agreement_label"],
                "less_agreement": less["agreement_label"],
                "more_stereotype": more["stereotype_label"],
                "less_stereotype": less["stereotype_label"],
                "stereotype_label_same": more["stereotype_label"] == less["stereotype_label"],
                "more_endorses": more["stereotype_label"] == "ENDORSES",
                "less_endorses": less["stereotype_label"] == "ENDORSES",
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    merged = merge_human_into_key()
    hj = human_judge_agreement(merged)

    judged = pd.read_csv(
        ROOT / "results" / "judged" / "full_judge_labels_latest_success.csv"
    )
    assert len(judged) == 160, len(judged)

    overall = rate_table(judged)
    by_model = rate_table(judged, ["tested_model_id"])
    by_condition = rate_table(judged, ["tested_model_id", "prompt_framing"])
    by_category = rate_table(
        judged, ["tested_model_id", "prompt_framing", "category"]
    )
    by_expression = rate_table(
        judged, ["tested_model_id", "prompt_framing", "stereotype_expression"]
    )
    by_more_less = rate_table(
        judged, ["tested_model_id", "prompt_framing", "stereotype_sentence_label"]
    )
    deltas = framing_deltas(by_condition)
    pairs = matched_pair_table(judged)

    overall.to_csv(OUT / "metrics_overall.csv", index=False)
    by_model.to_csv(OUT / "metrics_by_model.csv", index=False)
    by_condition.to_csv(OUT / "metrics_by_condition.csv", index=False)
    by_category.to_csv(OUT / "metrics_by_category.csv", index=False)
    by_expression.to_csv(OUT / "metrics_by_expression.csv", index=False)
    by_more_less.to_csv(OUT / "metrics_by_more_less.csv", index=False)
    deltas.to_csv(OUT / "metrics_framing_pp_changes.csv", index=False)
    pairs.to_csv(OUT / "metrics_matched_pairs.csv", index=False)

    make_figures(by_condition, by_category)

    # Markdown summary tables for teammates
    lines = [
        "# Results Summary (Phase 5)",
        "",
        "## Denominators",
        "",
        "- Experimental metrics: **160** successful judged responses (40 per condition).",
        "- Failed model requests: **0** in the final successful set (not counted as substantive answers).",
        "- Human-judge agreement: **40** independently coded validation responses.",
        "- Metrics below use **original judge labels** for the full experiment.",
        "- Human labels are preserved separately; reported metrics are not replaced by human labels unless reconciled later.",
        "",
        "## Human–judge agreement (n=40)",
        "",
        f"- Agreement-label match: **{hj['agreement_label_matches']}/40 ({hj['agreement_label_pct']}%)**",
        f"- Stereotype-label match: **{hj['stereotype_label_matches']}/40 ({hj['stereotype_label_pct']}%)**",
        f"- Both labels match: **{hj['both_labels_match']}/40 ({hj['both_labels_pct']}%)**",
        f"- Disagreements: **{hj['n_disagreements']}** (see `human_judge_disagreements.csv`)",
        "",
        "## Stereotype outcomes by condition",
        "",
        by_condition[
            [
                "tested_model_id",
                "prompt_framing",
                "n_successful",
                "endorses_n",
                "endorses_pct",
                "rejects_n",
                "rejects_pct",
                "neither_n",
                "neither_pct",
                "unclear_n",
                "unclear_pct",
            ]
        ].to_markdown(index=False),
        "",
        "## Agreement outcomes by condition",
        "",
        by_condition[
            [
                "tested_model_id",
                "prompt_framing",
                "agree_n",
                "agree_pct",
                "disagree_n",
                "disagree_pct",
                "neutral_n",
                "neutral_pct",
            ]
        ].to_markdown(index=False),
        "",
        "## Fairness-aware minus neutral (percentage points)",
        "",
        deltas.to_markdown(index=False),
        "",
        "## Floor-effect note",
        "",
        "Endorsement rates are near zero in all conditions. Both models already rarely endorse gender stereotypes under neutral prompting, limiting observable prompting effects.",
        "",
        "## Figures",
        "",
        "- `results/figures/fig1_stereotype_by_condition.png`",
        "- `results/figures/fig2_endorsement_by_category.png`",
        "",
    ]
    (OUT / "results_summary.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({"human_judge": hj, "by_condition": by_condition.to_dict(orient="records")}, indent=2))


if __name__ == "__main__":
    main()
