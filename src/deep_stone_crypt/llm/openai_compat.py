from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from deep_stone_crypt.llm import ProviderError
from deep_stone_crypt.llm.http import post_json


@dataclass
class OpenAICompatibleProvider:
    """Any server that speaks /chat/completions, such as llama.cpp or Ollama."""

    base_url: str
    model: str
    api_key: str = ""
    name: str = "openai-compatible"

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> OpenAICompatibleProvider:
        base = env.get("DSC_OPENAI_BASE_URL", "")
        model = env.get("DSC_OPENAI_MODEL", "")
        if not base:
            raise ProviderError(
                "DSC_OPENAI_BASE_URL is not set (for example http://localhost:8080/v1)"
            )
        if not model:
            raise ProviderError("DSC_OPENAI_MODEL is not set")
        return cls(
            base_url=base.rstrip("/"), model=model, api_key=env.get("DSC_OPENAI_API_KEY", "")
        )

    def complete(self, system: str, user: str) -> str:
        headers = {"authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        data = post_json(
            f"{self.base_url}/chat/completions",
            headers,
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.2,
            },
        )
        choices = data.get("choices")
        if isinstance(choices, list) and choices and isinstance(choices[0], dict):
            message = choices[0].get("message")
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                return message["content"]
        raise ProviderError("response contained no message content")
