import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
if not key:
    raise SystemExit("GEMINI_API_KEY is missing from .env")

BASE = "https://generativelanguage.googleapis.com/v1beta"
HEAD = {"x-goog-api-key": key}  # header, so the key never appears in a URL or error
MODELS = ["gemini-flash-lite-latest", "gemini-3.1-flash-lite-preview",
          "gemini-3-flash-preview", "gemini-flash-latest"]
PROMPT = "Write one calm sentence warning the public that air quality (AQI 180) will be unhealthy tomorrow."

for name in MODELS:
    body = {
        "contents": [{"parts": [{"text": PROMPT}]}],
        "generationConfig": {"maxOutputTokens": 300},
    }
    start = time.time()
    try:
        r = requests.post(f"{BASE}/models/{name}:generateContent", headers=HEAD, json=body, timeout=30)
        secs = time.time() - start
        if r.ok:
            parts = r.json()["candidates"][0]["content"].get("parts", [])
            text = " ".join(p.get("text", "") for p in parts).strip()
            print(f"{name}: OK in {secs:.1f}s -> {text}")
        else:
            msg = r.json().get("error", {}).get("message", r.text)[:120].replace("\n", " ")
            print(f"{name}: HTTP {r.status_code} in {secs:.1f}s -> {msg}")
    except requests.exceptions.RequestException as e:
        print(f"{name}: FAILED after {time.time() - start:.1f}s ({type(e).__name__})")