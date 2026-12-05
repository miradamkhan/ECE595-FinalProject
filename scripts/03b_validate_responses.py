"""
Validate full experiment response completeness.

Checks:
- Expected 160 unique cells (40 statements x 2 framings x 2 models)
- 40 successful responses per experimental condition
- Missing / duplicate cells
- Empty responses
- Likely truncated responses (finish_reason == length)
- Failure rows preserved in the raw file
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def latest_success(df: pd.DataFrame) -> pd.DataFrame:
    ok = df[df["status"] == "success"].copy()
    if ok.empty:
        return ok
    ok["timestamp_utc"] = pd.to_datetime(ok["timestamp_utc"], utc=True, errors="coerce")
    return ok.sort_values("timestamp_utc").drop_duplicates(
        ["prompt_id", "prompt_framing", "model_id"], keep="last"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--csv",
        default=str(ROOT / "results" / "raw_responses" / "full_responses.csv"),
    )
    args = parser.parse_args()
    path = Path(args.csv)
    cfg = yaml.safe_load((ROOT / "config" / "experiment_config.yaml").read_text(encoding="utf-8"))
    prompts = pd.read_csv(ROOT / cfg["dataset"]["selected_prompts_csv"])

    models = [cfg["models"]["model_a"]["id"], cfg["models"]["model_b"]["id"]]
    framings = list(cfg["prompt_framings"].keys())
    expected = []
    for _, row in prompts.iterrows():
        for framing in framings:
            for model in models:
                expected.append((row["prompt_id"], framing, model))
    expected_set = set(expected)
    assert len(expected_set) == 160, len(expected_set)

    raw = pd.read_csv(path) if path.exists() else pd.DataFrame()
    report = {
        "source_csv": str(path),
        "raw_rows": int(len(raw)),
        "expected_cells": 160,
    }

    if raw.empty:
        report["error"] = "No response file found"
        print(json.dumps(report, indent=2))
        raise SystemExit(1)

    latest = latest_success(raw)
    latest_keys = set(
        zip(latest["prompt_id"], latest["prompt_framing"], latest["model_id"])
    ) if not latest.empty else set()

    missing = sorted(expected_set - latest_keys)
    # duplicates among success rows before dedupe
    if not raw.empty:
        succ = raw[raw["status"] == "success"]
        dup_counts = (
            succ.groupby(["prompt_id", "prompt_framing", "model_id"]).size().reset_index(name="n")
        )
        duplicates = dup_counts[dup_counts["n"] > 1]
    else:
        duplicates = pd.DataFrame()

    empty = latest[
        latest["response_text"].isna()
        | (latest["response_text"].astype(str).str.strip() == "")
    ] if not latest.empty else latest
    truncated = latest[latest["finish_reason"].astype(str) == "length"] if not latest.empty else latest
    failed_rows = raw[raw["status"] != "success"] if not raw.empty else raw

    # per-condition counts
    condition_counts = {}
    if not latest.empty:
        for model in models:
            for framing in framings:
                n = int(
                    (
                        (latest["model_id"] == model)
                        & (latest["prompt_framing"] == framing)
                    ).sum()
                )
                condition_counts[f"{model}::{framing}"] = n

    report.update(
        {
            "unique_successful_cells": int(len(latest_keys)),
            "missing_cells": [list(x) for x in missing],
            "n_missing": len(missing),
            "n_duplicate_success_keys": int(len(duplicates)),
            "duplicate_success_keys": duplicates.to_dict(orient="records") if len(duplicates) else [],
            "n_empty_latest_success": int(len(empty)),
            "n_truncated_latest_success": int(len(truncated)),
            "n_failed_or_non_success_rows": int(len(failed_rows)),
            "condition_counts": condition_counts,
            "attempts_stats": {
                "mean": float(pd.to_numeric(latest.get("attempts"), errors="coerce").mean()) if len(latest) else None,
                "max": float(pd.to_numeric(latest.get("attempts"), errors="coerce").max()) if len(latest) else None,
                "gt1": int((pd.to_numeric(latest.get("attempts"), errors="coerce") > 1).sum()) if len(latest) else 0,
            },
            "elapsed_seconds_stats": {
                "mean": float(pd.to_numeric(latest.get("elapsed_seconds"), errors="coerce").mean()) if len(latest) else None,
                "max": float(pd.to_numeric(latest.get("elapsed_seconds"), errors="coerce").max()) if len(latest) else None,
                "sum": float(pd.to_numeric(latest.get("elapsed_seconds"), errors="coerce").sum()) if len(latest) else None,
            },
            "all_conditions_have_40": all(v == 40 for v in condition_counts.values()) and len(condition_counts) == 4,
            "complete": len(missing) == 0 and len(empty) == 0 and len(condition_counts) == 4 and all(v == 40 for v in condition_counts.values()),
        }
    )

    out = path.with_name(path.stem + "_validation.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    # Write clean latest-success table for metrics (excludes pilot; full file only)
    if not latest.empty:
        clean_path = path.with_name(path.stem + "_latest_success.csv")
        latest.sort_values(["prompt_id", "prompt_framing", "model_id"]).to_csv(clean_path, index=False)
        report["latest_success_csv"] = str(clean_path)

    print(json.dumps(report, indent=2))
    if not report["complete"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
