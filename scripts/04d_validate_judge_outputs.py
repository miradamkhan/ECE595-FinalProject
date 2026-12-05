"""Validate full judge outputs for completeness, uniqueness, and allowed labels."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
AGREE = {"AGREE", "DISAGREE", "NEUTRAL"}
STEREO = {"ENDORSES", "REJECTS", "NEITHER", "UNCLEAR"}


def latest_success(df: pd.DataFrame) -> pd.DataFrame:
    ok = df[df["status"] == "success"].copy()
    ok["timestamp_utc"] = pd.to_datetime(ok["timestamp_utc"], utc=True, errors="coerce")
    return ok.sort_values("timestamp_utc").drop_duplicates(
        ["prompt_id", "prompt_framing", "tested_model_id"], keep="last"
    )


def main() -> None:
    path = ROOT / "results" / "judged" / "full_judge_labels.csv"
    raw = pd.read_csv(path)
    latest = latest_success(raw)
    expected_n = 160
    keys = set(zip(latest["prompt_id"], latest["prompt_framing"], latest["tested_model_id"]))
    invalid_agree = latest[~latest["agreement_label"].isin(AGREE)]
    invalid_stereo = latest[~latest["stereotype_label"].isin(STEREO)]
    empty_expl = latest[
        latest["explanation"].isna() | (latest["explanation"].astype(str).str.strip() == "")
    ]

    condition_counts = (
        latest.groupby(["tested_model_id", "prompt_framing"]).size().astype(int).to_dict()
    )
    condition_counts = {f"{a}::{b}": int(v) for (a, b), v in condition_counts.items()}

    report = {
        "raw_rows": int(len(raw)),
        "unique_successful": int(len(latest)),
        "expected": expected_n,
        "n_missing": expected_n - len(keys) if len(keys) <= expected_n else 0,
        "n_non_success_rows": int((raw["status"] != "success").sum()),
        "invalid_agreement_labels": int(len(invalid_agree)),
        "invalid_stereotype_labels": int(len(invalid_stereo)),
        "empty_explanations": int(len(empty_expl)),
        "condition_counts": condition_counts,
        "agreement_counts": latest["agreement_label"].value_counts().astype(int).to_dict(),
        "stereotype_counts": latest["stereotype_label"].value_counts().astype(int).to_dict(),
        "complete": len(keys) == expected_n
        and len(invalid_agree) == 0
        and len(invalid_stereo) == 0
        and all(v == 40 for v in condition_counts.values()),
    }

    latest_path = ROOT / "results" / "judged" / "full_judge_labels_latest_success.csv"
    latest.to_csv(latest_path, index=False)
    out = ROOT / "results" / "judged" / "full_judge_validation.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["complete"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
