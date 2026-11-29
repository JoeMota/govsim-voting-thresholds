"""LLM clients. Every client returns the same shape so the runner can log raw
responses and token usage for auditing and cost tracking:

    {"content": str, "usage": {"prompt_tokens": int, "completion_tokens": int}, "raw": dict}
"""
import json
import os
import subprocess
import threading
import time
import urllib.error
import urllib.request

TRANSIENT = {408, 409, 425, 429, 500, 502, 503, 504}


class ModelError(RuntimeError):
    pass


def _post(url, payload, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.load(response)


class Ollama:
    """Local Ollama server (self-hosted GPU)."""
    backend = "ollama"

    def __init__(self, model="gpt-oss:20b", url="http://127.0.0.1:11434", think="medium",
                 temperature=0.3, num_ctx=8192, **_):
        self.model, self.url = model, url.rstrip("/")
        self.think, self.temperature, self.num_ctx = think, temperature, num_ctx

    def config(self):
        return {"backend": self.backend, "model": self.model, "think": self.think,
                "temperature": self.temperature, "num_ctx": self.num_ctx}

    def chat(self, messages, seed, schema=None):
        payload = {"model": self.model, "messages": messages, "stream": False, "think": self.think,
                   "options": {"seed": seed, "temperature": self.temperature, "num_ctx": self.num_ctx}}
        if schema is not None:
            payload["format"] = schema
        result = _post(self.url + "/api/chat", payload, {}, 300)
        if not result.get("done") or result.get("done_reason") == "length":
            raise ModelError("Incomplete model response")
        return {"content": result["message"]["content"],
                "usage": {"prompt_tokens": result.get("prompt_eval_count", 0),
                          "completion_tokens": result.get("eval_count", 0)},
                "raw": result}


class _GcloudToken:
    """Access token from VERTEX_ACCESS_TOKEN or `gcloud auth print-access-token`.
    Nothing is written to disk; the token is refreshed every 40 minutes or on 401."""

    def __init__(self):
        self.lock, self.token, self.at = threading.Lock(), None, 0

    def get(self, force=False):
        with self.lock:
            if os.environ.get("VERTEX_ACCESS_TOKEN") and not force:
                return os.environ["VERTEX_ACCESS_TOKEN"]
            if force or not self.token or time.time() - self.at > 2400:
                out = subprocess.run(["gcloud", "auth", "print-access-token"], check=True,
                                     capture_output=True, text=True)
                self.token, self.at = out.stdout.strip(), time.time()
            return self.token


class VertexOpenAI:
    """Vertex AI managed open-model API (pay per token), OpenAI-compatible endpoint.

    Optional request fields (structured output, reasoning effort, seed) are sent when
    configured; if the endpoint rejects one with HTTP 400 it is dropped once, recorded in
    `dropped`, and never sent again, so the run can continue and the change is auditable.
    """
    backend = "vertex"

    def __init__(self, model, project=None, location="global", temperature=0.3,
                 max_tokens=4096, reasoning_effort=None, json_mode="schema", timeout=300,
                 max_retries=6, **_):
        self.model = model
        self.project = project or os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("VERTEX_PROJECT")
        if not self.project:
            raise ModelError("Set --project or GOOGLE_CLOUD_PROJECT")
        self.location, self.temperature, self.max_tokens = location, temperature, max_tokens
        self.reasoning_effort, self.json_mode = reasoning_effort, json_mode
        self.timeout, self.max_retries = timeout, max_retries
        host = "aiplatform.googleapis.com" if location == "global" else f"{location}-aiplatform.googleapis.com"
        self.url = (f"https://{host}/v1/projects/{self.project}/locations/{location}"
                    "/endpoints/openapi/chat/completions")
        self.tokens = _GcloudToken()
        self.dropped = set()
        self.lock = threading.Lock()

    def config(self):
        return {"backend": self.backend, "model": self.model, "location": self.location,
                "temperature": self.temperature, "max_tokens": self.max_tokens,
                "reasoning_effort": self.reasoning_effort, "json_mode": self.json_mode,
                "dropped_fields": sorted(self.dropped)}

    def _payload(self, messages, seed, schema):
        p = {"model": self.model, "messages": messages, "temperature": self.temperature,
             "max_tokens": self.max_tokens}
        optional = {"seed": seed}
        if self.reasoning_effort:
            optional["reasoning_effort"] = self.reasoning_effort
        if schema is not None and self.json_mode == "schema":
            optional["response_format"] = {"type": "json_schema",
                                           "json_schema": {"name": "reply", "schema": schema, "strict": True}}
        elif schema is not None and self.json_mode == "object":
            optional["response_format"] = {"type": "json_object"}
        with self.lock:
            p.update({k: v for k, v in optional.items() if k not in self.dropped})
        return p

    def chat(self, messages, seed, schema=None):
        delay, refreshed = 2.0, False
        for attempt in range(self.max_retries):
            payload = self._payload(messages, seed, schema)
            try:
                result = _post(self.url, payload, {"Authorization": "Bearer " + self.tokens.get()}, self.timeout)
            except urllib.error.HTTPError as exc:
                body = exc.read().decode(errors="replace")[:2000]
                if exc.code == 401 and not refreshed:
                    self.tokens.get(force=True); refreshed = True; continue
                if exc.code == 400:
                    for field in ("response_format", "reasoning_effort", "seed"):
                        if field in payload and field in body:
                            with self.lock: self.dropped.add(field)
                            break
                    else:
                        raise ModelError(f"HTTP 400: {body}")
                    continue
                if exc.code in TRANSIENT and attempt < self.max_retries - 1:
                    time.sleep(delay); delay = min(delay * 2, 60); continue
                raise ModelError(f"HTTP {exc.code}: {body}")
            except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
                if attempt < self.max_retries - 1:
                    time.sleep(delay); delay = min(delay * 2, 60); continue
                raise ModelError(f"Network error: {exc}")
            choice = result["choices"][0]
            if choice.get("finish_reason") == "length":
                raise ModelError("Response truncated (max_tokens)")
            usage = result.get("usage") or {}
            prompt, completion = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
            # Some endpoints (Gemini) leave reasoning tokens out of completion_tokens but bill them;
            # total_tokens always includes them, so count every non-prompt token as output.
            completion = max(completion, usage.get("total_tokens", 0) - prompt)
            return {"content": choice["message"].get("content") or "",
                    "usage": {"prompt_tokens": prompt, "completion_tokens": completion},
                    "raw": result}
        raise ModelError("Retries exhausted")


class VertexAnthropic:
    """Claude on Vertex AI (Anthropic Messages API through `rawPredict`, pay per token).

    Extended thinking is off unless `thinking_budget` is set, matching the paper's no-reasoning
    baseline. The JSON schema is already in every prompt, so replies are parsed and repaired by
    the runner exactly as for the other clients. Claude has no sampling seed; `seed` is ignored.
    """
    backend = "vertex-anthropic"

    def __init__(self, model, project=None, location="global", temperature=0.3, max_tokens=2048,
                 thinking_budget=None, timeout=300, max_retries=6, **_):
        self.model = model
        self.project = project or os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("VERTEX_PROJECT")
        if not self.project:
            raise ModelError("Set --project or GOOGLE_CLOUD_PROJECT")
        self.location, self.temperature, self.max_tokens = location, temperature, max_tokens
        self.thinking_budget, self.timeout, self.max_retries = thinking_budget, timeout, max_retries
        host = "aiplatform.googleapis.com" if location == "global" else f"{location}-aiplatform.googleapis.com"
        self.url = (f"https://{host}/v1/projects/{self.project}/locations/{location}"
                    f"/publishers/anthropic/models/{model}:rawPredict")
        self.tokens = _GcloudToken()

    def config(self):
        return {"backend": self.backend, "model": self.model, "location": self.location,
                "temperature": self.temperature, "max_tokens": self.max_tokens,
                "thinking_budget": self.thinking_budget, "seed": "unsupported"}

    def _payload(self, messages):
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        turns = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system"]
        p = {"anthropic_version": "vertex-2023-10-16", "messages": turns, "max_tokens": self.max_tokens}
        if system:
            p["system"] = system
        if self.thinking_budget:
            p["thinking"] = {"type": "enabled", "budget_tokens": self.thinking_budget}
        else:
            p["temperature"] = self.temperature
        return p

    def chat(self, messages, seed, schema=None):
        delay, refreshed = 2.0, False
        payload = self._payload(messages)
        for attempt in range(self.max_retries):
            try:
                result = _post(self.url, payload, {"Authorization": "Bearer " + self.tokens.get()}, self.timeout)
            except urllib.error.HTTPError as exc:
                body = exc.read().decode(errors="replace")[:2000]
                if exc.code == 401 and not refreshed:
                    self.tokens.get(force=True); refreshed = True; continue
                if (exc.code in TRANSIENT or exc.code == 529) and attempt < self.max_retries - 1:
                    time.sleep(delay); delay = min(delay * 2, 60); continue
                raise ModelError(f"HTTP {exc.code}: {body}")
            except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
                if attempt < self.max_retries - 1:
                    time.sleep(delay); delay = min(delay * 2, 60); continue
                raise ModelError(f"Network error: {exc}")
            if result.get("stop_reason") == "max_tokens":
                raise ModelError("Response truncated (max_tokens)")
            usage = result.get("usage") or {}
            text = "".join(b.get("text", "") for b in result.get("content", []) if b.get("type") == "text")
            return {"content": text,
                    "usage": {"prompt_tokens": usage.get("input_tokens", 0),
                              "completion_tokens": usage.get("output_tokens", 0)},
                    "raw": result}
        raise ModelError("Retries exhausted")


def load_model(name, presets_path, **overrides):
    """Build a client from a preset in configs/models.json (or a raw model id)."""
    presets = json.loads(open(presets_path).read())["models"]
    spec = dict(presets.get(name, {"backend": "ollama", "model": name}))
    spec.update({k: v for k, v in overrides.items() if v is not None})
    backend = spec.pop("backend")
    prices = spec.pop("price_per_million", None)
    client = {"ollama": Ollama, "vertex": VertexOpenAI, "vertex-anthropic": VertexAnthropic}[backend](**spec)
    client.preset, client.prices = name, prices
    return client
