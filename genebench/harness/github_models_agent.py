"""Agent that calls models via GitHub Models (Azure AI inference endpoint)."""

import logging

from openai import OpenAI

from genebench.harness.base_agent import BaseAgent

logger = logging.getLogger(__name__)

GITHUB_MODELS_BASE_URL = "https://models.inference.ai.azure.com"


class GitHubModelsAgent(BaseAgent):
    """Calls models hosted on GitHub Models (Azure AI Inference).

    Uses a GitHub personal access token (or GITHUB_TOKEN) as the API key.

    Example usage::

        agent = GitHubModelsAgent(
            model="gpt-4o",
            api_key="ghp_...",
        )
    """

    def __init__(self, model: str, api_key: str, **kwargs):
        super().__init__(model=model, api_key=api_key, **kwargs)
        self._client = OpenAI(
            api_key=api_key,
            base_url=GITHUB_MODELS_BASE_URL,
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
