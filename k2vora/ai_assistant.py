"""Built-in K2VORA AI assistant backed by the operator's securely stored OpenAI key."""
from __future__ import annotations
import json
import urllib.request
from .voice import get_openai_api_key


class K2VORAAssistant:
    def __init__(self, api_key: str | None = None, model: str = "gpt-4o-mini", opener=None):
        self.api_key = (api_key if api_key is not None else get_openai_api_key()).strip()
        self.model = model
        self.opener = opener or urllib.request.urlopen
        self.history: list[dict[str, str]] = []

    def ask(self, prompt: str, context: str = "") -> str:
        if not self.api_key:
            raise RuntimeError("Save an OpenAI API key in the Voice Recognition settings first.")
        if not prompt.strip():
            raise ValueError("Enter a question or instruction.")
        system = (
            "You are K2VORA AI, an assistant inside church and ministry management and live production software. "
            "Help operators with service preparation, Bible study, lyrics, announcements, graphics, streaming, "
            "church administration and reports. Be accurate, concise and respectful. Never claim to have changed "
            "the app or performed a transaction unless the app confirms it. Do not invent Bible quotations. "
            "Use only supplied local context for church-specific facts."
        )
        messages = [{"role": "system", "content": system + ("\nLocal context: " + context if context else "")}]
        messages.extend(self.history[-18:])
        messages.append({"role": "user", "content": prompt.strip()})
        request = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps({"model": self.model, "messages": messages, "temperature": 0.3}).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        try:
            with self.opener(request, timeout=90) as response:
                data = json.loads(response.read().decode("utf-8"))
            answer = str(data["choices"][0]["message"]["content"]).strip()
            if not answer:
                raise RuntimeError("The AI service returned an empty response.")
        except Exception as exc:
            raise RuntimeError(f"K2VORA AI request failed: {exc}") from exc
        self.history.extend([{"role": "user", "content": prompt.strip()},
                             {"role": "assistant", "content": answer}])
        return answer
