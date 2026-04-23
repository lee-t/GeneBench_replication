"""Agent that calls models via the Anthropic API."""

import logging

import anthropic

from genebench.harness.base_agent import BaseAgent

logger = logging.getLogger(__name__)


class AnthropicAgent(BaseAgent):
    """Calls Anthropic Claude models using the Anthropic client library.

    Example usage::

        agent = AnthropicAgent(
            model="claude-3-5-sonnet-20241022",
            api_key="sk-ant-...",
        )
    """

    def __init__(self, model: str, api_key: str, **kwargs):
        super().__init__(model=model, api_key=api_key, **kwargs)
        self._client = anthropic.Anthropic(
            api_key=api_key,
            timeout=float(self.timeout),
        )

    def _build_system_prompt(self, problem: dict) -> str:  # noqa: ARG002
        return (
            "You are an expert bioinformatics AI assistant. Answer questions about genomics, "
            "bioinformatics, and related topics accurately and concisely. "
            "Provide your final answer clearly."
        )

    def _call_api(self, messages: list) -> str:
        # Anthropic API separates the system prompt from the messages list.
        system_content = ""
        filtered_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_content = msg["content"]
            else:
                filtered_messages.append(msg)

        response = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system=system_content,
            messages=filtered_messages,
        )
        # response.content is a list of ContentBlock objects
        return "".join(
            block.text for block in response.content if hasattr(block, "text")
        )
