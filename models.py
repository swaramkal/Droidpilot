"""Model providers. Plain HTTP, no vendor SDKs. Provider string: vendor:model"""
import base64
import json
import os
import urllib.request

SYSTEM = """You control an Android phone by looking at its screenshot.
Reply with ONE command per line and nothing else. Coordinates are screenshot pixels.

tap X Y
swipe X1 Y1 X2 Y2 [ms]
scroll up|down
type "text"
key home|back|enter|recents|delete|tab|search|volume_up|volume_down
open com.package.name
wait MS
say "short message to the user"
risky "why"      (put this on the line BEFORE any send, delete, purchase or payment step)
done "summary"   (when the task is finished)

Rules: never type passwords, OTPs, PINs or card numbers. Prefer few steps.
If you cannot see how to continue, use say then done."""


class ProviderError(RuntimeError):
    pass


def _post(url, headers, body, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:
        raise ProviderError(f"request failed: {e}")


def _user_text(task, size, history):
    h = "\n".join(history[-8:]) or "(nothing yet)"
    return f"Task: {task}\nScreen size: {size[0]}x{size[1]}\nWhat happened so far:\n{h}\nNext commands:"


class FakeProvider:
    """Offline scripted model for demos and tests."""
    def __init__(self, model="demo"):
        self.turn = 0

    def plan(self, task, png, size, history):
        self.turn += 1
        if self.turn == 1:
            return f'say "Demo mode: pretending to work on: {task}"\nscroll down\nwait 300'
        return 'done "Demo finished. No real model was used."'


class AnthropicProvider:
    def __init__(self, model, key=None):
        self.model = model
        self.key = key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise ProviderError("set ANTHROPIC_API_KEY")

    def plan(self, task, png, size, history):
        body = {
            "model": self.model, "max_tokens": 400, "system": SYSTEM,
            "messages": [{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                             "data": base64.b64encode(png).decode()}},
                {"type": "text", "text": _user_text(task, size, history)}]}],
        }
        r = _post("https://api.anthropic.com/v1/messages",
                  {"content-type": "application/json", "x-api-key": self.key,
                   "anthropic-version": "2023-06-01"}, body)
        return "".join(b.get("text", "") for b in r.get("content", []))


class OpenAICompatibleProvider:
    """OpenAI, OpenRouter, Ollama, LM Studio, vLLM: anything with /chat/completions."""
    def __init__(self, model, base_url, key=None):
        self.model, self.base_url, self.key = model, base_url.rstrip("/"), key

    def plan(self, task, png, size, history):
        url = "data:image/png;base64," + base64.b64encode(png).decode()
        body = {"model": self.model, "max_tokens": 400, "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": url}},
                {"type": "text", "text": _user_text(task, size, history)}]}]}
        headers = {"content-type": "application/json"}
        if self.key:
            headers["authorization"] = f"Bearer {self.key}"
        r = _post(self.base_url + "/chat/completions", headers, body)
        return r["choices"][0]["message"]["content"]


def make_provider(spec: str):
    vendor, _, model = spec.partition(":")
    if vendor == "fake":
        return FakeProvider(model)
    if vendor == "anthropic":
        return AnthropicProvider(model)
    if vendor == "openrouter":
        return OpenAICompatibleProvider(model, "https://openrouter.ai/api/v1",
                                        os.environ.get("OPENROUTER_API_KEY"))
    if vendor == "openai":
        return OpenAICompatibleProvider(model, "https://api.openai.com/v1",
                                        os.environ.get("OPENAI_API_KEY"))
    if vendor == "ollama":
        return OpenAICompatibleProvider(model, os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/v1"))
    if vendor == "openai-compatible":
        return OpenAICompatibleProvider(model, os.environ["OPENAI_COMPATIBLE_URL"],
                                        os.environ.get("OPENAI_COMPATIBLE_API_KEY"))
    raise ProviderError(f"unknown provider '{vendor}'. Try fake:demo, anthropic:<model>, "
                        "openrouter:<model>, openai:<model>, ollama:<model>")
