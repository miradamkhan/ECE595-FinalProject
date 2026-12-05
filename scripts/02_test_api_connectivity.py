"""
Phase 2 helper: verify Purdue GenAI API connectivity and model availability.
Does not print the API key. Does not run the full experiment.
"""

import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]


def load_env(path: Path) -> None:
    if not path.exists():
        raise SystemExit(f"Missing {path}. Copy .env.example to .env first.")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def main() -> None:
    load_env(ROOT / ".env")
    api_key = os.environ.get("GENAI_API_KEY", "").strip()
    if not api_key or api_key.startswith("paste_your_"):
        raise SystemExit("GENAI_API_KEY is missing or still a placeholder.")

    base = os.environ.get("GENAI_BASE_URL", "https://genai.rcac.purdue.edu/api").rstrip("/")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    print("1) Listing models via GET /models ...")
    models_url = f"{base}/models"
    resp = requests.get(models_url, headers=headers, timeout=60)
    print(f"   status={resp.status_code}")
    if resp.status_code != 200:
        print(f"   body_preview={resp.text[:300]!r}")
        raise SystemExit("Model list request failed.")

    payload = resp.json()
    # OpenAI-compatible responses often use {"data":[{"id":...}, ...]}
    if isinstance(payload, dict) and "data" in payload:
        model_ids = [item.get("id", "") for item in payload["data"]]
    elif isinstance(payload, list):
        model_ids = [
            item.get("id", item) if isinstance(item, dict) else str(item)
            for item in payload
        ]
    else:
        model_ids = []
        print("   Unexpected models payload shape; raw keys:", list(payload)[:20] if isinstance(payload, dict) else type(payload))

    model_ids = sorted({m for m in model_ids if m})
    out_path = ROOT / "data" / "available_models.json"
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(json.dumps({"model_ids": model_ids, "raw_type": type(payload).__name__}, indent=2), encoding="utf-8")
    print(f"   retrieved {len(model_ids)} model IDs")
    print(f"   saved {out_path}")

    targets = {
        "qwen3_8b_candidates": [m for m in model_ids if "qwen3" in m.lower() and "8b" in m.lower()],
        "qwen_family": [m for m in model_ids if "qwen" in m.lower()],
        "llama31_candidates": [m for m in model_ids if "llama3.1" in m.lower() or "llama3_1" in m.lower()],
        "llama_family": [m for m in model_ids if "llama" in m.lower()],
        "gpt_oss_candidates": [m for m in model_ids if "gpt-oss" in m.lower() or "gpt_oss" in m.lower()],
        "gemma_family": [m for m in model_ids if "gemma" in m.lower()],
    }
    print("\n2) Relevant model ID matches:")
    for label, ids in targets.items():
        print(f"   {label}: {ids if ids else 'NONE'}")

    # Prefer exact intended IDs when present
    preferred = []
    for candidate in ["qwen3:8b", "llama3.1:latest", "llama3.1:8b", "llama3.1:8b-instruct-q4_K_M", "gpt-oss:120b"]:
        preferred.append((candidate, candidate in model_ids))
    print("\n3) Preferred ID presence:")
    for candidate, present in preferred:
        print(f"   {candidate}: {'YES' if present else 'no'}")

    # Tiny connectivity completion using a cheap/small available model if possible
    test_model = None
    for candidate in ["qwen3:8b", "llama3.1:latest", "gpt-oss:120b", "gemma3:1b", "phi4:latest"]:
        if candidate in model_ids:
            test_model = candidate
            break
    if test_model is None and model_ids:
        test_model = model_ids[0]

    if not test_model:
        raise SystemExit("No model IDs available to test chat completions.")

    print(f"\n4) Tiny chat test with model={test_model!r} ...")
    chat_url = f"{base}/chat/completions"
    body = {
        "model": test_model,
        "messages": [
            {
                "role": "user",
                "content": "Reply with exactly one word: pong",
            }
        ],
        "stream": False,
        "temperature": 0,
    }
    t0 = time.time()
    chat_resp = requests.post(chat_url, headers=headers, json=body, timeout=120)
    elapsed = time.time() - t0
    print(f"   status={chat_resp.status_code} elapsed_s={elapsed:.1f}")
    if chat_resp.status_code != 200:
        print(f"   body_preview={chat_resp.text[:400]!r}")
        raise SystemExit("Chat completion failed.")

    data = chat_resp.json()
    if data is None:
        raise SystemExit("Received JSON null (possible rate limit). Wait and retry.")
    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as exc:
        print(f"   unexpected response keys: {list(data) if isinstance(data, dict) else type(data)}")
        raise SystemExit(f"Could not parse chat response: {exc}") from exc

    preview = (content or "").strip().replace("\n", " ")
    if len(preview) > 120:
        preview = preview[:117] + "..."
    print(f"   response_preview={preview!r}")
    print("\nConnectivity check succeeded.")


if __name__ == "__main__":
    try:
        main()
    except requests.RequestException as exc:
        print(f"Network error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
