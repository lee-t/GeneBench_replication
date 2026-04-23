"""Scoring logic for GeneBench problem answers."""

import re
from typing import Any, Dict, List, Union


class Scorer:
    """Evaluates agent answers against expected answers for each problem."""

    # ------------------------------------------------------------------
    # Single-problem scoring
    # ------------------------------------------------------------------

    def score_answer(self, problem: dict, agent_answer: str) -> dict:
        """Score a single agent answer against the expected answer.

        Returns a dict with keys: score (float), correct (bool), explanation (str).
        """
        answer_type = problem.get("answer_type", "contains")
        expected: Union[str, List[str]] = problem["expected_answer"]
        agent_ans_lower = agent_answer.lower().strip()

        correct = self._evaluate(answer_type, expected, agent_ans_lower, agent_answer, problem)
        score = 1.0 if correct else 0.0

        return {
            "score": score,
            "correct": correct,
            "explanation": f"Expected: {expected!r} | Got: {agent_answer[:200]!r}",
        }

    def _evaluate(
        self,
        answer_type: str,
        expected: Union[str, List[str]],
        agent_lower: str,
        agent_original: str,
        problem: dict,
    ) -> bool:
        if answer_type == "exact_match":
            if isinstance(expected, list):
                return any(agent_lower == e.lower().strip() for e in expected)
            return agent_lower == expected.lower().strip()

        elif answer_type == "contains":
            # All items must appear in the answer (AND logic)
            if isinstance(expected, list):
                return all(e.lower() in agent_lower for e in expected)
            return expected.lower() in agent_lower

        elif answer_type == "contains_any":
            # At least one item must appear in the answer (OR logic)
            if isinstance(expected, list):
                return any(e.lower() in agent_lower for e in expected)
            return expected.lower() in agent_lower

        elif answer_type == "numeric":
            return self._evaluate_numeric(expected, agent_original, problem)

        elif answer_type == "regex":
            pattern = expected if isinstance(expected, str) else expected[0]
            return bool(re.search(pattern, agent_original, re.IGNORECASE))

        else:  # "manual" – requires human evaluation; default to not scored
            return False

    def _evaluate_numeric(
        self,
        expected: Union[str, List[str]],
        agent_answer: str,
        problem: dict,
    ) -> bool:
        try:
            match = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", agent_answer)
            if not match:
                return False
            agent_num = float(match.group())
            exp_val = expected if isinstance(expected, str) else expected[0]
            exp_num = float(exp_val)
            tolerance = problem.get("scoring_rubric", {}).get("tolerance", 0.01)
            # Use relative tolerance when |expected| > 0, else fall back to absolute tolerance
            allowed = abs(exp_num) * tolerance if exp_num != 0 else tolerance
            return abs(agent_num - exp_num) <= allowed
        except (ValueError, AttributeError):
            return False

    # ------------------------------------------------------------------
    # Batch scoring
    # ------------------------------------------------------------------

    def score_all(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate scores across all results.

        Each element of *results* must contain at minimum:
            - "category" (str)
            - "score" (float)
            - "correct" (bool)

        Returns a summary dict with overall and per-category breakdowns.
        """
        by_category: Dict[str, Dict[str, Any]] = {}
        total_score = 0.0
        total_problems = len(results)

        for r in results:
            cat = r.get("category", "unknown")
            if cat not in by_category:
                by_category[cat] = {"correct": 0, "total": 0, "score": 0.0}
            by_category[cat]["total"] += 1
            by_category[cat]["score"] += r.get("score", 0.0)
            if r.get("correct", False):
                by_category[cat]["correct"] += 1
            total_score += r.get("score", 0.0)

        for cat, stats in by_category.items():
            t = stats["total"]
            stats["accuracy"] = stats["correct"] / t if t > 0 else 0.0

        return {
            "overall_score": total_score / total_problems if total_problems > 0 else 0.0,
            "overall_correct": sum(1 for r in results if r.get("correct", False)),
            "total_problems": total_problems,
            "by_category": by_category,
        }
