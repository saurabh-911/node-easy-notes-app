import os
from abc import ABC, abstractmethod


class LLMClient(ABC):

    @abstractmethod
    def chat(self, messages, temperature=0.7):
        pass


class OpenRouterClient(LLMClient):

    def __init__(self, api_key=None, model="openai/gpt-4o-mini", base_url="https://openrouter.ai/api/v1"):
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        self.model = model
        self.base_url = base_url

    def chat(self, messages, temperature=0.7):
        import json
        import urllib.request

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": "Bearer " + self.api_key,
            "HTTP-Referer": "https://github.com/kilo-org/kilocode",
            "X-Title": "AI Coding Agent",
        }

        req = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
        )

        with urllib.request.urlopen(req, timeout=120) as response:
            body = json.loads(response.read().decode("utf-8"))

        return body["choices"][0]["message"]["content"]
