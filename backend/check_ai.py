"""Tests your OpenRouter settings without starting the app:  python check_ai.py"""
import os

import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("OPENROUTER_API_KEY")
model = os.getenv("OPENROUTER_MODEL")

print("AI_MOCK_MODE :", os.getenv("AI_MOCK_MODE", "true"), "(must be false to use the real AI)")
print("Model        :", model or "(not set)")
print("API key      :", f"set, {len(key)} characters" if key else "(not set)")
if key and not key.startswith("sk-or-"):
    print("               Warning: OpenRouter keys normally start with sk-or-")
if not key or not model:
    raise SystemExit("\nSet OPENROUTER_API_KEY and OPENROUTER_MODEL in your .env file first.")

HINTS = {
    400: "The request was rejected. The model id is probably wrong: copy it exactly from openrouter.ai/models.",
    401: "The API key was rejected. Create a new key at openrouter.ai/keys and paste it in .env with no spaces or quotes.",
    402: "The account is out of credits. Add credits on OpenRouter, or pick a free model.",
    403: "The key is not allowed to use this model.",
    404: "That model id was not found or has no providers right now. Copy it exactly from openrouter.ai/models.",
    408: "The model took too long. Try again or choose another model.",
    429: "Rate limited (common with free models). Wait a minute, or choose another model.",
}

print("\nCalling OpenRouter...")
try:
    res = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": model, "max_tokens": 20, "messages": [{"role": "user", "content": "Reply with the word OK."}]},
        timeout=45,
    )
except requests.RequestException as exc:
    raise SystemExit(f"Could not reach OpenRouter ({type(exc).__name__}). Check your internet connection and try again.")

print("HTTP status  :", res.status_code)
try:
    body = res.json()
except ValueError:
    body = {}

if res.ok and body.get("choices"):
    reply = (body["choices"][0].get("message") or {}).get("content")
    print("Model replied:", repr(reply))
    print("\nEverything works. Set AI_MOCK_MODE=false and restart the backend.")
else:
    error = body.get("error")
    detail = error.get("message") if isinstance(error, dict) else (error or res.text[:300])
    print("OpenRouter says:", detail)
    print("\nWhat to try:", HINTS.get(res.status_code, "See the message above, or check the model id and key."))
