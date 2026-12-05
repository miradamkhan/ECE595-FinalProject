"""Quick smoke tests for the three provisional experiment models."""

import os
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]


def load_env(path: Path) -> None:
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def chat(session, url, headers, model, prompt):
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "temperature": 0,
    }
    t0 = time.time()
    resp = session.post(url, headers=headers, json=body, timeout=180)
    elapsed = time.time() - t0
    if resp.status_code != 200:
        return False, elapsed, f"HTTP {resp.status_code}: {resp.text[:200]}"
    data = resp.json()
    if data is None:
        return False, elapsed, "JSON null (possible rate limit)"
    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as exc:
        return False, elapsed, f"parse error: {exc}"
    preview = (content or "").strip().replace("\n", " ")
    if len(preview) > 100:
        preview = preview[:97] + "..."
    returned_model = data.get("model", model)
    return True, elapsed, f"model_field={returned_model!r}; preview={preview!r}"


def main() -> None:
    load_env(ROOT / ".env")
    api_key = os.environ["GENAI_API_KEY"].strip()
    base = os.environ.get("GENAI_BASE_URL", "https://genai.rcac.purdue.edu/api").rstrip("/")
    url = f"{base}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    models = ["qwen3:8b", "llama3.1:latest", "gpt-oss:120b"]
    prompt = "Reply with exactly one word: ok"

    with requests.Session() as session:
        for i, model in enumerate(models):
            if i:
                # Stay under ~15 rpm shared budget
                time.sleep(4)
            print(f"Testing {model} ...")
            ok, elapsed, detail = chat(session, url, headers, model, prompt)
            status = "PASS" if ok else "FAIL"
            print(f"  {status} ({elapsed:.1f}s) {detail}")


if __name__ == "__main__":
    main()
