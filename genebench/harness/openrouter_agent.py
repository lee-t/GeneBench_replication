"""Agent that calls models via OpenRouter (https://openrouter.ai)."""

import logging

from openai import OpenAI

from genebench.harness.base_agent import BaseAgent

logger = logging.getLogger(__name__)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterAgent(BaseAgent):
    """Calls any model available through the OpenRouter API.

    Compatible with the OpenAI client library – simply overrides the base URL.

    Example usage::

        agent = OpenRouterAgent(
            model="anthropic/claude-3-5-sonnet",
            api_key="sk-or-...",
        )
    """

    def __init__(self, model: str, api_key: str, **kwargs):
        super().__init__(model=model, api_key=api_key, **kwargs)
        self._client = OpenAI(
            api_key=api_key,
            base_url=OPENROUTER_BASE_URL,
            timeout=self.timeout,
        )

    def _call_api(self, messages: list) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        return response.choices[0].message.content or ""
