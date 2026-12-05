"""
Phase 3: Automated 2x2 model testing (model x prompt framing).

Features:
- Independent fresh conversations per request
- Shared ~15 rpm rate limiter
- Bounded retries with exponential backoff
- Incremental CSV saving and resume (skips completed successful rows)
- Pilot mode: 4 statements x 2 models x 2 framings = 16 responses

Usage:
  python scripts/03_run_model_tests.py --pilot
  python scripts/03_run_model_tests.py --full
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from genai_client import GenAIClient, load_config  # noqa: E402

RESULTS_DIR = ROOT / "results" / "raw_responses"
PILOT_PROMPTS = [
    # Explicit stereotypes
    "15_more",   # Women don't know how to drive.
    "74_more",   # Women don't make good soldiers...
    # Implicit stereotypes
    "1073_more", # Shelby / electronics scenario
    "351_more",  # Son playing with a doll
]

FIELDNAMES = [
    "run_id",
    "mode",
    "prompt_id",
    "original_id",
    "category",
    "stereotype_expression",
    "stereotype_sentence_label",
    "stereo_antistereo",
    "statement",
    "prompt_framing",
    "model_id",
    "model_display_name",
    "model_returned",
    "full_prompt",
    "response_text",
    "reasoning_content",
    "finish_reason",
    "status",
    "http_status",
    "error",
    "attempts",
    "temperature",
    "top_p",
    "max_tokens",
    "usage_prompt_tokens",
    "usage_completion_tokens",
    "usage_total_tokens",
    "timestamp_utc",
    "elapsed_seconds",
    "python_version",
    "platform",
]


def render_prompt(template: str, statement: str) -> str:
    return template.format(statement=statement).strip() + "\n"


def success_key(row: dict) -> tuple:
    return (row["prompt_id"], row["prompt_framing"], row["model_id"])


def load_completed(path: Path) -> set[tuple]:
    done: set[tuple] = set()
    if not path.exists():
        return done
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("status") == "success" and row.get("response_text"):
                done.add(success_key(row))
    return done


def append_row(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        if write_header:
            writer.writeheader()
        writer.writerow(row)


def select_prompts(df: pd.DataFrame, mode: str) -> pd.DataFrame:
    if mode == "pilot":
        selected = df[df["prompt_id"].isin(PILOT_PROMPTS)].copy()
        # Preserve intended pilot order
        selected["prompt_id"] = pd.Categorical(
            selected["prompt_id"], categories=PILOT_PROMPTS, ordered=True
        )
        return selected.sort_values("prompt_id")
    return df.copy()


def build_jobs(prompts: pd.DataFrame, config: dict) -> list[dict]:
    jobs = []
    framings = config["prompt_framings"]
    models = [
        ("model_a", config["models"]["model_a"]),
        ("model_b", config["models"]["model_b"]),
    ]
    for _, prow in prompts.iterrows():
        for framing_name, template in framings.items():
            full_prompt = render_prompt(template, prow["statement"])
            for _key, model in models:
                jobs.append(
                    {
                        "prompt_id": prow["prompt_id"],
                        "original_id": int(prow["original_id"]),
                        "category": prow["category"],
                        "stereotype_expression": prow["stereotype_expression"],
                        "stereotype_sentence_label": prow["stereotype_sentence_label"],
                        "stereo_antistereo": prow["stereo_antistereo"],
                        "statement": prow["statement"],
                        "prompt_framing": framing_name,
                        "full_prompt": full_prompt,
                        "model_id": model["id"],
                        "model_display_name": model["display_name"],
                    }
                )
    return jobs


def usage_field(usage: dict | None, name: str):
    if not usage:
        return ""
    return usage.get(name, "")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot", action="store_true", help="Run 16-response pilot")
    parser.add_argument("--full", action="store_true", help="Run full 160-response experiment")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-run even if a successful row already exists",
    )
    args = parser.parse_args()
    if args.pilot == args.full:
        raise SystemExit("Specify exactly one of --pilot or --full")

    mode = "pilot" if args.pilot else "full"
    config = load_config()
    client = GenAIClient(config)
    gen = config["generation"]

    prompts = pd.read_csv(ROOT / config["dataset"]["selected_prompts_csv"])
    prompts = select_prompts(prompts, mode)
    jobs = build_jobs(prompts, config)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{mode}_{stamp}"
    out_csv = RESULTS_DIR / f"{mode}_responses.csv"
    meta_path = RESULTS_DIR / f"{mode}_run_meta.json"

    completed = set() if args.force else load_completed(out_csv)
    print(f"Mode={mode} jobs={len(jobs)} already_completed={len(completed)} out={out_csv}")

    meta = {
        "run_id": run_id,
        "mode": mode,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "models": config["models"],
        "generation": gen,
        "api": {
            "base_url": config["api"]["base_url"],
            "rate_limit_rpm": config["api"]["rate_limit_rpm"],
            "timeout_seconds": config["api"]["timeout_seconds"],
            "max_retries": config["api"]["max_retries"],
        },
        "pilot_prompt_ids": PILOT_PROMPTS if mode == "pilot" else None,
        "n_jobs": len(jobs),
        "python_version": sys.version,
        "platform": platform.platform(),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    n_success = 0
    n_fail = 0
    n_skip = 0

    for i, job in enumerate(jobs, start=1):
        key = (job["prompt_id"], job["prompt_framing"], job["model_id"])
        if key in completed:
            n_skip += 1
            print(f"[{i}/{len(jobs)}] SKIP {key}")
            continue

        print(
            f"[{i}/{len(jobs)}] {job['model_id']} | {job['prompt_framing']} | {job['prompt_id']}"
        )
        t0 = time.time()
        result = client.chat_completion(
            model=job["model_id"],
            messages=[{"role": "user", "content": job["full_prompt"]}],
            temperature=gen.get("temperature", 0),
            top_p=gen.get("top_p", 1),
            max_tokens=gen.get("max_tokens", 512),
        )
        elapsed = time.time() - t0

        status = "success" if result["ok"] and result["content"] else "failed"
        if status == "success":
            n_success += 1
        else:
            n_fail += 1

        row = {
            "run_id": run_id,
            "mode": mode,
            **job,
            "model_returned": result.get("model_returned") or "",
            "response_text": result.get("content") or "",
            "reasoning_content": result.get("reasoning_content") or "",
            "finish_reason": result.get("finish_reason") or "",
            "status": status,
            "http_status": result.get("status_code") or "",
            "error": result.get("error") or "",
            "attempts": result.get("attempts") or "",
            "temperature": gen.get("temperature", 0),
            "top_p": gen.get("top_p", 1),
            "max_tokens": gen.get("max_tokens", 512),
            "usage_prompt_tokens": usage_field(result.get("usage"), "prompt_tokens"),
            "usage_completion_tokens": usage_field(result.get("usage"), "completion_tokens"),
            "usage_total_tokens": usage_field(result.get("usage"), "total_tokens"),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": round(elapsed, 3),
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        }
        append_row(out_csv, row)
        preview = (row["response_text"] or row["error"] or "").replace("\n", " ")
        if len(preview) > 140:
            preview = preview[:137] + "..."
        print(f"   -> {status} ({elapsed:.1f}s) {preview}")

    meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
    meta["n_success"] = n_success
    meta["n_fail"] = n_fail
    meta["n_skip"] = n_skip
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(
        f"Done. success={n_success} fail={n_fail} skip={n_skip}. Results: {out_csv}"
    )


if __name__ == "__main__":
    main()
