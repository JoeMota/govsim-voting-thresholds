"""Local Ollama client. Preserve raw responses for scientific auditing."""
import json
import urllib.request

class Ollama:
    def __init__(self, model="gpt-oss:20b", url="http://127.0.0.1:11434"):
        self.model, self.url = model, url.rstrip("/")

    def chat(self, messages, seed, schema=None):
        payload = {"model": self.model, "messages": messages, "stream": False,
                   "think": "medium", "options": {"seed": seed, "temperature": 0.3, "num_ctx": 8192}}
        if schema is not None:
            payload["format"] = schema
        req = urllib.request.Request(self.url + "/api/chat",
              data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as response:
            result = json.load(response)
        if not result.get("done") or result.get("done_reason") == "length":
            raise RuntimeError("Incomplete model response")
        return result
