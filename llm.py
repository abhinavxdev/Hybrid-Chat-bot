import json
import os
import re
import time
import urllib.error
import urllib.request

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


class LLMError(Exception):
    pass


class LLM:
    def __init__(self):
        self.model = os.getenv("LLM_MODEL") or "openai/gpt-oss-120b"
        self.api_key = os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY")
        self.base_url = (os.getenv("LLM_BASE_URL") or GROQ_BASE_URL).rstrip("/")

    def ask_json(self, system, user):
        if not self.api_key:
            raise LLMError("Set GROQ_API_KEY (or LLM_API_KEY) in .env.")

        payload = json.dumps({
            "model": self.model,
            "temperature": 0,
            "max_tokens": 1024,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }).encode("utf-8")

        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "hybrid-chatbot/1.0",
            },
            method="POST",
        )

        last_err = None
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                content = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
                return parse_json(content)
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", errors="replace")
                last_err = LLMError(f"LLM call failed ({e.code}): {detail}")
                if e.code not in RETRYABLE_STATUS_CODES or attempt == 5:
                    raise last_err from e
            except Exception as e:
                last_err = LLMError(f"LLM call failed: {e}")
                if attempt == 5:
                    raise last_err from e
            time.sleep(min(2 ** attempt, 16))

        raise last_err


def parse_json(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise LLMError(f"Model did not return JSON: {text[:200]!r}")
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as e:
        raise LLMError(f"Bad JSON from model: {e}") from e
