from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from deep_stone_crypt.llm import ProviderError
from deep_stone_crypt.llm.http import post_json

DEFAULT_BASE_URL = "https://api.anthropic.com"
API_VERSION = "2023-06-01"
MAX_TOKENS = 4096


@dataclass
class AnthropicProvider:
    api_key: str
    model: str
    base_url: str = DEFAULT_BASE_URL
    name: str = "anthropic"

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> AnthropicProvider:
        key = env.get("ANTHROPIC_API_KEY", "")
        model = env.get("DSC_ANTHROPIC_MODEL", "")
        if not key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        if not model:
            raise ProviderError("DSC_ANTHROPIC_MODEL is not set")
        base = env.get("DSC_ANTHROPIC_BASE_URL", DEFAULT_BASE_URL)
        return cls(api_key=key, model=model, base_url=base.rstrip("/"))

    def complete(self, system: str, user: str) -> str:
        data = post_json(
            f"{self.base_url}/v1/messages",
            {"x-api-key": self.api_key, "anthropic-version": API_VERSION},
            {
                "model": self.model,
                "max_tokens": MAX_TOKENS,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        blocks = data.get("content")
        if isinstance(blocks, list):
            text = "".join(
                b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"
            )
            if text:
                return text
        raise ProviderError("Anthropic response contained no text")
