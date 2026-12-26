import os
import time

import requests

from monitoring.llm_log import record

BASE = "https://generativelanguage.googleapis.com/v1beta"
# (model, timeout in seconds). Keep the names here so they are easy to change.
MODELS = [("gemini-flash-lite-latest", 30), ("gemini-3-flash-preview", 30), ("gemini-3.1-flash-lite-preview", 45)]


def call_llm(agent, prompt, template_text, validate=None):
    """Try each model in turn; if all fail, use the rule-based template. Every attempt is logged."""
    key = os.getenv("GEMINI_API_KEY")
    for i, (name, timeout) in enumerate(MODELS):
        nxt = MODELS[i + 1][0] if i + 1 < len(MODELS) else "rule_template"
        start = time.time()
        if not key:
            record(agent, name, prompt, "GEMINI_API_KEY missing", 0, "no_key", nxt)
            continue
        try:
            r = requests.post(
                f"{BASE}/models/{name}:generateContent",
                headers={"x-goog-api-key": key},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"maxOutputTokens": 1200}},
                timeout=timeout,
            )
            secs = time.time() - start
            if not r.ok:
                record(agent, name, prompt, r.text[:300], secs, f"http_{r.status_code}", nxt)
                continue
            cand = r.json()["candidates"][0]
            parts = cand.get("content", {}).get("parts", [])
            text = " ".join(p.get("text", "") for p in parts).strip()
            if cand.get("finishReason") != "STOP" or not text:
                record(agent, name, prompt, text or "empty reply", secs, "incomplete", nxt)
                continue
            if validate and not validate(text):
                record(agent, name, prompt, text, secs, "invalid_format", nxt)
                continue
            record(agent, name, prompt, text, secs, "ok", "")
            return text, name
        except requests.exceptions.RequestException as e:
            record(agent, name, prompt, type(e).__name__, time.time() - start, "error", nxt)
        except (KeyError, IndexError, ValueError) as e:
            record(agent, name, prompt, f"bad response: {type(e).__name__}", time.time() - start, "bad_response", nxt)
    record(agent, "rule_template", prompt, template_text, 0, "template_used", "")
    return template_text, "rule_template"