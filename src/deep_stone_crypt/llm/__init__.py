"""Optional LLM providers. The deterministic path never imports them."""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Protocol

PROVIDER_NAMES = ("mock", "anthropic", "openai-compatible")


class ProviderError(Exception):
    """A provider is misconfigured or a request to it failed."""


class Provider(Protocol):
    name: str

    def complete(self, system: str, user: str) -> str: ...


def get_provider(name: str, env: Mapping[str, str] | None = None) -> Provider:
    """Build a provider by name. Network providers are imported only when asked for."""
    env = os.environ if env is None else env
    if name == "mock":
        from deep_stone_crypt.llm.mock import MockProvider

        return MockProvider()
    if name == "anthropic":
        from deep_stone_crypt.llm.anthropic import AnthropicProvider

        return AnthropicProvider.from_env(env)
    if name == "openai-compatible":
        from deep_stone_crypt.llm.openai_compat import OpenAICompatibleProvider

        return OpenAICompatibleProvider.from_env(env)
    raise ProviderError(f"unknown provider '{name}'; choose one of: {', '.join(PROVIDER_NAMES)}")
