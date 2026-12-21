from __future__ import annotations

from deep_stone_crypt.llm.prompts import extract_draft


class MockProvider:
    """Deterministic stand-in: returns the draft unchanged, so polishing is a no-op."""

    name = "mock"

    def complete(self, system: str, user: str) -> str:
        return extract_draft(user)
