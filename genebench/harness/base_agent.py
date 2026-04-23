"""Abstract base class for all benchmark agents."""

from abc import ABC, abstractmethod
import time
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """Abstract base class for benchmark agents."""

    def __init__(
        self,
        model: str,
        api_key: str,
        max_tokens: int = 4096,
        temperature: float = 0.0,
        timeout: int = 60,
        **kwargs,
    ):
        self.model = model
        self.api_key = api_key
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.timeout = timeout

    def run_problem(self, problem: dict) -> dict:
        """Run the agent on a single problem.

        Returns a result dict with keys:
            problem_id, answer, reasoning, tool_calls, elapsed_seconds, error
        """
        system_prompt = self._build_system_prompt(problem)
        user_message = self._build_user_message(problem)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
        start_time = time.time()
        try:
            response = self._call_api(messages)
            elapsed = time.time() - start_time
            logger.debug("Problem %d answered in %.2fs", problem["id"], elapsed)
            return {
                "problem_id": problem["id"],
                "answer": response,
                "reasoning": response,
                "tool_calls": [],
                "elapsed_seconds": elapsed,
                "error": None,
            }
        except Exception as exc:
            elapsed = time.time() - start_time
            logger.error("Error on problem %d: %s", problem["id"], exc)
            return {
                "problem_id": problem["id"],
                "answer": "",
                "reasoning": "",
                "tool_calls": [],
                "elapsed_seconds": elapsed,
                "error": str(exc),
            }

    def _build_system_prompt(self, problem: dict) -> str:  # noqa: ARG002
        return (
            "You are an expert bioinformatics AI assistant. Answer questions about genomics, "
            "bioinformatics, and related topics accurately and concisely. "
            "Provide your final answer clearly."
        )

    def _build_user_message(self, problem: dict) -> str:
        parts = []
        if problem.get("context"):
            parts.append(f"Context:\n{problem['context']}\n")
        parts.append(f"Question: {problem['question']}")
        parts.append("\nProvide a concise, accurate answer.")
        return "\n".join(parts)

    @abstractmethod
    def _call_api(self, messages: list) -> str:
        """Send *messages* to the model API and return the response text."""
