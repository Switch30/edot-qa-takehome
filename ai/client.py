"""
Pluggable AI client. Gemini is the only provider wired up - the one this project actually
has a subscription for - but callers depend only on the `AIClient` interface, not the SDK,
so adding another provider later means adding a subclass here, not touching
`ai/data_generator.py` or `ai/triage.py`.

`get_client()` returns `None` when no provider is configured (`AI_API_KEY` unset) - every
caller in this package treats that as the expected offline case, not an error, and falls
back to deterministic data (Faker) or a deterministic report (evidence-only triage).
"""
from __future__ import annotations

import abc
import os

from dotenv import load_dotenv

# Web/mobile conftest.py already load .env when this package runs inside pytest, but
# ai/triage.py is also meant to run standalone (`python -m ai.triage`) with no conftest in
# the picture - load it here, once, so AI_API_KEY/AI_PROVIDER/AI_MODEL are populated either
# way. load_dotenv() doesn't override already-set env vars, so this is a no-op under pytest.
load_dotenv()


class AIClient(abc.ABC):
    @abc.abstractmethod
    def complete(self, prompt: str) -> str:
        """Single-turn text completion. Raises on transport/auth failure - callers decide
        how to fall back, this layer doesn't swallow errors."""


class GeminiClient(AIClient):
    def __init__(self, api_key: str, model: str):
        from google import genai  # imported lazily so the package works without the SDK installed

        self._client = genai.Client(api_key=api_key)
        self._model = model

    def complete(self, prompt: str) -> str:
        response = self._client.models.generate_content(model=self._model, contents=prompt)
        return response.text or ""


_PROVIDERS = {
    "gemini": (GeminiClient, "gemini-3.6-flash"),
}


def get_client() -> AIClient | None:
    api_key = os.environ.get("AI_API_KEY")
    if not api_key:
        return None

    provider = os.environ.get("AI_PROVIDER", "gemini").lower()
    if provider not in _PROVIDERS:
        raise ValueError(
            f"Unknown AI_PROVIDER: {provider!r} (implemented: {', '.join(_PROVIDERS)})"
        )
    client_cls, default_model = _PROVIDERS[provider]
    model = os.environ.get("AI_MODEL") or default_model
    return client_cls(api_key=api_key, model=model)
