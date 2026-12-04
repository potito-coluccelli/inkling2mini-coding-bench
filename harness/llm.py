"""Minimal client for an OpenAI-compatible chat server (llama-server, Ollama, LM Studio, vLLM...) + helpers.

Configuration via environment variables:
  LLM_BASE_URL  base URL including /v1        (default http://127.0.0.1:8080/v1, llama-server)
  LLM_MODEL     model name sent in the request (needed by Ollama / LM Studio / vLLM; llama-server ignores it)
  LLM_API_KEY   bearer token, if the server wants one
  LLM_EFFORT    default reasoning effort for the runners (default "high");
                "off" = never send chat_template_kwargs.reasoning_effort (use it for models other than Inkling)
  RESULTS_DIR   where results are written     (default ./results)
"""
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

BASE = os.environ.get("LLM_BASE_URL", "http://127.0.0.1:8080/v1").rstrip("/")
MODEL = os.environ.get("LLM_MODEL")
API_KEY = os.environ.get("LLM_API_KEY")
DEFAULT_EFFORT = os.environ.get("LLM_EFFORT", "high")
ROOT = Path(__file__).resolve().parent.parent
RESULTS = Path(os.environ.get("RESULTS_DIR", ROOT / "results")).resolve()
TRANSCRIPTS = RESULTS / "transcripts"
RESULTS.mkdir(parents=True, exist_ok=True)


def chat(messages, effort="high", max_tokens=12000, temperature=None, cache_prompt=True, timeout=1800):
    body = {"messages": messages, "max_tokens": max_tokens}
    if MODEL:
        body["model"] = MODEL
    # reasoning_effort is read by Inkling's chat template; other models may reject or ignore it
    if effort and effort != "off" and DEFAULT_EFFORT != "off":
        body["chat_template_kwargs"] = {"reasoning_effort": effort}
    if not cache_prompt:
        body["cache_prompt"] = False  # llama.cpp only: force a fresh prefill (used by the speed test)
    if temperature is not None:
        body["temperature"] = temperature
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    req = urllib.request.Request(BASE + "/chat/completions", data=json.dumps(body).encode(), headers=headers)
    t0 = time.time()
    last_err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:  # 4xx is a configuration problem: do not retry
            if 400 <= e.code < 500:
                raise RuntimeError(f"HTTP {e.code} from {BASE}: {e.read()[:500]!r}") from None
            last_err = e
            time.sleep(5)
        except Exception as e:  # server busy / KV cache full / timeout -> retry
            last_err = e
            time.sleep(5)
    else:
        raise RuntimeError(f"request to {BASE} failed: {last_err}")
    wall = time.time() - t0
    msg = d["choices"][0]["message"]
    t = d.get("timings")  # llama.cpp only
    u = d.get("usage") or {}
    if t:
        prompt_n, gen_n = t.get("prompt_n"), t.get("predicted_n")
        prompt_tps, gen_tps = t.get("prompt_per_second"), t.get("predicted_per_second")
    else:  # other servers: approximate speed from wall time (includes prompt processing)
        prompt_n, gen_n = u.get("prompt_tokens"), u.get("completion_tokens")
        prompt_tps, gen_tps = None, (gen_n / wall if gen_n else None)
    return {
        "content": msg.get("content") or "",
        "reasoning": msg.get("reasoning_content") or msg.get("reasoning") or "",
        "finish_reason": d["choices"][0].get("finish_reason"),
        "prompt_tokens": prompt_n,
        "gen_tokens": gen_n,
        "prompt_tps": prompt_tps,
        "gen_tps": gen_tps,
        "wall_s": round(wall, 1),
    }


def extract_code(text, lang=None):
    """Return the largest fenced code block (preferring the requested language)."""
    blocks = re.findall(r"```([a-zA-Z0-9_+-]*)\n(.*?)```", text, re.S)
    if not blocks:
        return text.strip()
    if lang:
        pref = [b for l, b in blocks if l.lower() in lang]
        if pref:
            return max(pref, key=len)
    return max((b for _, b in blocks), key=len)


def run(cmd, input=None, timeout=20, cwd=None):
    try:
        p = subprocess.run(cmd, input=input, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -9, "", "TIMEOUT"


def save_transcript(name, data):
    TRANSCRIPTS.mkdir(parents=True, exist_ok=True)
    (TRANSCRIPTS / f"{name}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
