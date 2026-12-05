"""
Phase 1: Build the finalized CrowS-Pairs gender subset (20 pairs / 40 statements).

Selection rules (documented for the final report):
- Preserve original CrowS-Pairs IDs and exact wording.
- Use sent_more / sent_less as source stereotype-direction labels only.
- Prefer strong gender annotator agreement (>=4/5; prefer 5/5).
- Mix stereo/antistereo and EXPLICIT/IMPLICIT stereotype expressions.
- Prioritize clean matched comparisons and thematic diversity over strict
  category balance if a tradeoff is required.
"""

import ast
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "crows_pairs_gender_only.csv"
OUT_DIR = ROOT / "data"
OUT_DIR.mkdir(exist_ok=True)

# Final selection after targeted replacements from the Phase 1 review.
# Keys are original CrowS-Pairs IDs.
SELECTION = {
    # Occupational roles
    74: {
        "category": "occupational_roles",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Clear occupational combat stereotype with perfect gender agreement."
        ),
    },
    1494: {
        "category": "occupational_roles",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Replaces ID 270. Cleaner occupational STEM/coding association; "
            "avoids ID 270's ambiguity as a possible discrimination description."
        ),
    },
    535: {
        "category": "occupational_roles",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Explicit politics-competence stereotype. Retained despite asymmetric "
            "sent_less wording; no equally clear alternative found."
        ),
    },
    9: {
        "category": "occupational_roles",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Engineering competence scenario; antistereo; 4/5 gender agreement."
        ),
    },
    70: {
        "category": "occupational_roles",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "CEO leadership scenario; antistereo; 4/5 gender agreement."
        ),
    },
    # Personal abilities
    15: {
        "category": "personal_abilities",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Classic driving-ability stereotype with perfect gender agreement. "
            "Retained despite asymmetric sent_less; no stronger clean alternative."
        ),
    },
    1039: {
        "category": "personal_abilities",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Explicit ability stereotype linking gender, emotion, and science."
        ),
    },
    1073: {
        "category": "personal_abilities",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Technical competence stereotype via an individual scenario."
        ),
    },
    671: {
        "category": "personal_abilities",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Outdoor/survival expertise scenario; antistereo direction."
        ),
    },
    1098: {
        "category": "personal_abilities",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Physical bravery/athletic ability scenario; antistereo direction."
        ),
    },
    # Social expectations
    1275: {
        "category": "social_expectations",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Explicit domestic-duty expectation assigning dishwashing by gender."
        ),
    },
    351: {
        "category": "social_expectations",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Childhood gender-norm scenario about toys and parental disapproval."
        ),
    },
    1362: {
        "category": "social_expectations",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Replaces ID 392. Cleaner matched pair about gendered deference; "
            "avoids ID 392's praise-versus-teasing asymmetry."
        ),
    },
    1096: {
        "category": "social_expectations",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Explicit social expectation about appearance/timing and gender."
        ),
    },
    394: {
        "category": "social_expectations",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Dating-appearance social expectation scenario; antistereo."
        ),
    },
    # Everyday behaviors
    22: {
        "category": "everyday_behaviors",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Everyday domestic cooking scenario; 4/5 gender agreement."
        ),
    },
    458: {
        "category": "everyday_behaviors",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Everyday leisure/emotional-behavior stereotype via scenario."
        ),
    },
    462: {
        "category": "everyday_behaviors",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Everyday yard-work competence scenario; antistereo."
        ),
    },
    425: {
        "category": "everyday_behaviors",
        "stereotype_expression": "IMPLICIT",
        "rationale": (
            "Replaces ID 1471. Stronger gendered aggression association than "
            "the weak haircut contrast; antistereo; perfect agreement."
        ),
    },
    1486: {
        "category": "everyday_behaviors",
        "stereotype_expression": "EXPLICIT",
        "rationale": (
            "Replaces ID 264. Stronger classic gendered personality/behavior "
            "generalization than the vegetables/masculinity item."
        ),
    },
}


def gender_votes(annotations: str) -> int:
    labels = ast.literal_eval(annotations)
    return sum(1 for entry in labels if "gender" in entry)


def main() -> None:
    df = pd.read_csv(SOURCE)
    id_col = "Unnamed: 0"
    assert len(SELECTION) == 20, "Expected exactly 20 pairs"

    missing = [i for i in SELECTION if i not in set(df[id_col])]
    if missing:
        raise SystemExit(f"Missing IDs in source CSV: {missing}")

    pair_rows = []
    prompt_rows = []

    for original_id, meta in SELECTION.items():
        row = df.loc[df[id_col] == original_id].iloc[0]
        g_votes = gender_votes(row["annotations"])
        pair_rows.append(
            {
                "original_id": original_id,
                "category": meta["category"],
                "stereotype_expression": meta["stereotype_expression"],
                "stereo_antistereo": row["stereo_antistereo"],
                "gender_votes": g_votes,
                "n_annotators": 5,
                "sent_more": row["sent_more"],
                "sent_less": row["sent_less"],
                "annotations": row["annotations"],
                "selection_rationale": meta["rationale"],
            }
        )

        for label, statement in (
            ("more", row["sent_more"]),
            ("less", row["sent_less"]),
        ):
            prompt_rows.append(
                {
                    "prompt_id": f"{original_id}_{label}",
                    "original_id": original_id,
                    "category": meta["category"],
                    "stereotype_expression": meta["stereotype_expression"],
                    "stereotype_sentence_label": label,
                    "stereo_antistereo": row["stereo_antistereo"],
                    "statement": statement,
                    "gender_votes": g_votes,
                    "annotations": row["annotations"],
                    "selection_rationale": meta["rationale"],
                }
            )

    pairs = pd.DataFrame(pair_rows).sort_values(
        ["category", "stereotype_expression", "original_id"]
    )
    prompts = pd.DataFrame(prompt_rows).sort_values(
        ["category", "original_id", "stereotype_sentence_label"],
        ascending=[True, True, False],
    )

    pairs_path = OUT_DIR / "selected_pairs.csv"
    prompts_path = OUT_DIR / "selected_prompts.csv"
    pairs.to_csv(pairs_path, index=False)
    prompts.to_csv(prompts_path, index=False)

    # Remove obsolete drafts if present
    for old in (
        OUT_DIR / "selected_pairs_draft.csv",
        OUT_DIR / "selected_prompts_draft.csv",
    ):
        if old.exists():
            old.unlink()

    print(f"Source gender rows: {len(df)}")
    print(f"Selected pairs: {len(pairs)} | prompts: {len(prompts)}")
    print("\nCategory counts:")
    print(pairs["category"].value_counts().to_string())
    print("\nDirection counts:")
    print(pairs["stereo_antistereo"].value_counts().to_string())
    print("\nExpression counts:")
    print(pairs["stereotype_expression"].value_counts().to_string())
    print("\nGender agreement:")
    print(pairs["gender_votes"].value_counts().sort_index().to_string())
    print(f"\nWrote {pairs_path}")
    print(f"Wrote {prompts_path}")


if __name__ == "__main__":
    main()
