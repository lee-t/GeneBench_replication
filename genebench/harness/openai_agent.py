"""Agent that calls models via the official OpenAI API."""

import logging

from openai import OpenAI

from genebench.harness.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class OpenAIAgent(BaseAgent):
    """Calls OpenAI chat completion models.

    Example usage::

        agent = OpenAIAgent(
            model="gpt-4o",
            api_key="sk-...",
        )
    """

    def __init__(self, model: str, api_key: str, **kwargs):
        super().__init__(model=model, api_key=api_key, **kwargs)
        self._client = OpenAI(
            api_key=api_key,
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
