"""One function to call a chat model, whatever the provider.

Ollama, Gemini and xAI (Grok) all accept the OpenAI "chat completions" format,
so a single HTTP call covers every model the team is considering. Standard
library only (urllib), so there is nothing to install.

Every call is cached on disk: rerunning an experiment does not spend free-tier
quota again, and the cache doubles as a record of exactly what the model said.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

# provider -> (base URL, environment variable holding the API key)
PROVIDERS = {
    "ollama": ("http://localhost:11434/v1", None),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    "xai": ("https://api.x.ai/v1", "XAI_API_KEY"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "mock": (None, None),  # offline fake model for tests
}


@dataclass
class LLMConfig:
    provider: str
    model: str
    temperature: float = 0.0
    max_tokens: int = 400
    base_url: str | None = None  # overrides the provider default
    price_in_eur_per_m: float = 0.0  # EUR per 1M input tokens (0 on free tiers)
    price_out_eur_per_m: float = 0.0
    cache_dir: str = ".cache/llm"
    max_retries: int = 5


@dataclass
class LLMResult:
    text: str
    tokens_in: int
    tokens_out: int  # billed output: visible answer + hidden reasoning ("thinking") tokens
    cost_eur: float
    latency_s: float
    cached: bool
    tokens_reasoning: int = 0  # part of tokens_out the model used for thinking (0 for most models)


def load_dotenv(path: str = ".env") -> None:
    """Read KEY=VALUE lines from .env into the environment (no overwrite)."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def generate(messages: list[dict], cfg: LLMConfig) -> LLMResult:
    """Send chat messages to the model and return its text plus token counts."""
    key = _cache_key(messages, cfg)
    cache_file = Path(cfg.cache_dir) / f"{key}.json"
    if cache_file.exists():
        data = json.loads(cache_file.read_text(encoding="utf-8"))
        return LLMResult(**{**data, "cached": True})

    start = time.time()
    if cfg.provider == "mock":
        text, t_in, t_out = _mock_reply(messages)
        t_reason = 0
    else:
        text, t_in, t_out, t_reason = _http_chat(messages, cfg)
    cost = (t_in * cfg.price_in_eur_per_m + t_out * cfg.price_out_eur_per_m) / 1e6
    result = LLMResult(text, t_in, t_out, cost, round(time.time() - start, 2), False, t_reason)

    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(asdict(result), ensure_ascii=False), encoding="utf-8")
    return result


def _cache_key(messages, cfg) -> str:
    payload = [cfg.provider, cfg.model, cfg.temperature, cfg.max_tokens, messages]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()[:24]


def _http_chat(messages, cfg):
    default_url, key_env = PROVIDERS[cfg.provider]
    url = (cfg.base_url or default_url).rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    if key_env:
        api_key = os.environ.get(key_env)
        if not api_key:
            raise RuntimeError(f"Set {key_env} in your environment or .env file")
        headers["Authorization"] = f"Bearer {api_key}"
    body = json.dumps({
        "model": cfg.model,
        "messages": messages,
        "temperature": cfg.temperature,
        "max_tokens": cfg.max_tokens,
    }).encode()

    for attempt in range(cfg.max_retries):
        try:
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read())
            usage = data.get("usage") or {}
            text = data["choices"][0]["message"]["content"] or ""
            t_in, t_answer = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
            # Thinking models (e.g. gemini-3.8-flash) bill hidden reasoning tokens as output.
            # Some providers report them in completion_tokens_details, Gemini only in total_tokens.
            t_reason = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
            if t_reason is None:
                t_reason = max(0, usage.get("total_tokens", 0) - t_in - t_answer)
            return text.strip(), t_in, t_answer + t_reason, t_reason
        except urllib.error.HTTPError as e:
            # 429 = rate limit (common on free tiers), 5xx = server trouble: wait and retry
            if e.code in (429, 500, 502, 503, 504) and attempt < cfg.max_retries - 1:
                wait = float(e.headers.get("Retry-After") or 2 ** (attempt + 1))
                time.sleep(min(wait, 60))
                continue
            raise RuntimeError(f"{cfg.provider} HTTP {e.code}: {e.read()[:300]!r}") from e
        except (TimeoutError, urllib.error.URLError) as e:
            # no reply in time or connection dropped (overloaded free tiers): wait and retry
            if attempt < cfg.max_retries - 1:
                time.sleep(min(2 ** (attempt + 1), 60))
                continue
            raise RuntimeError(f"{cfg.provider}: no reply after {cfg.max_retries} tries ({e})") from e
    raise RuntimeError("unreachable")


def _mock_reply(messages):
    """Fake model: cites the first passage ID it sees. Lets tests run offline."""
    user = messages[-1]["content"]
    if "[" in user:
        first_id = user.split("[", 1)[1].split("]", 1)[0]
        text = f"Mock answer based on the first passage [{first_id}]."
    else:
        text = "Mock answer from memory."
    if "Confidence: NN%" in messages[0]["content"]:
        text += "\nConfidence: 80%"
    return text, len(user) // 4, len(text) // 4
