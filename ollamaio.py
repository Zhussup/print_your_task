"""Ollama Cloud client — https://ollama.com/api (direct cloud; Bearer key required).

Reference notes (skillama-api):
- native endpoints stream by default -> always send "stream": false
- cloud does NOT support structured outputs -> prompt for JSON, validate here
- 429 carries Retry-After; 502 = cloud model unreachable (retry briefly)
"""
import json
import os
import re
import time
import urllib.error
import urllib.request


class LlmError(RuntimeError):
    """Raised for anything wrong with the Ollama Cloud interaction."""


def load_dotenv(path):
    """Read KEY=VALUE lines into os.environ (existing env vars win)."""
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except FileNotFoundError:
        pass


def api_key():
    key = os.environ.get("OLLAMA_API_KEY", "").strip()
    if not key:
        raise LlmError(
            "OLLAMA_API_KEY is not set.\n"
            "  1. Create a key at https://ollama.com/settings/keys\n"
            '  2. Run:  export OLLAMA_API_KEY="oz_..."\n'
            '     (or save a file named .env in this folder: OLLAMA_API_KEY=oz_...)'
        )
    return key


def _post_json(url, payload, timeout, retries=4):
    body = json.dumps(payload).encode("utf-8")
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=body, headers={
            "Authorization": f"Bearer {api_key()}",
            "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")[:300]
            if e.code in (429, 502, 503, 504) and attempt < retries - 1:
                wait = 15.0 * (attempt + 1)
                ra = e.headers.get("Retry-After")
                if ra and ra.replace(".", "").isdigit():
                    wait = min(float(ra) + 1.0, 60.0)
                print(f"  · {e.code} from ollama.com — waiting {wait:.0f}s, retrying…")
                time.sleep(wait)
                continue
            last_err = f"ollama.com returned {e.code}: {detail}"
            break
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = f"network error calling ollama.com: {e}"
            if attempt < retries - 1:
                time.sleep(4.0 * (attempt + 1))
                continue
    raise LlmError(last_err or "request to ollama.com failed")


_THINK = re.compile(r"<think>.*?(?:</think>|$)", re.S)


def chat(model, messages, *, base, temperature=0.8, num_predict=4096, timeout=300):
    """One /api/chat round-trip; returns plain content (thinking stripped).

    Thinking models (deepseek pro etc.) can burn the whole reply into the separate
    `message.thinking` field and leave `content` empty — in that case we re-ask
    once with `think: false`, which the /api/chat `think` param supports.
    """

    def _once(payload):
        out = _post_json(f"{base}/chat", payload, timeout=timeout)
        msg = out.get("message") or {}
        return _THINK.sub("", msg.get("content") or "").strip()

    payload = {"model": model, "messages": messages, "stream": False,
               "options": {"temperature": temperature, "num_predict": num_predict}}
    content = _once(payload)
    if not content:
        payload["think"] = False
        content = _once(payload)
    if not content:
        raise LlmError(
            f"{model} returned an empty message (thinking-only reply? try another model: python hanyu.py models)")
    return content


def list_models(base):
    url = f"{base}/tags"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key()}"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return sorted(m.get("name", "") for m in data.get("models", []))
