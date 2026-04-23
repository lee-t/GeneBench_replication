#!/usr/bin/env python3
"""GeneBench – command-line benchmark runner."""

import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

from genebench.problems.registry import (
    REGISTRY,
    CATEGORIES,
    get_problems_by_category,
    get_problems_by_ids,
    get_problem,
)
from genebench.evaluators.scorer import Scorer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_benchmark.py",
        description="GeneBench – bioinformatics AI benchmark runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all problems
  python run_benchmark.py --list-problems

  # Dry-run: show problems 1-5 without calling any API
  python run_benchmark.py --provider openai --model gpt-4o --dry-run --problems 1-5

  # Run the full benchmark via OpenRouter
  python run_benchmark.py --provider openrouter --model anthropic/claude-3-5-sonnet

  # Run only sequence_analysis problems
  python run_benchmark.py --provider github --model gpt-4o --category sequence_analysis

  # Use a config file
  python run_benchmark.py --config config.yaml
""",
    )

    # Provider / model
    parser.add_argument(
        "--provider",
        choices=["openrouter", "github", "openai", "anthropic"],
        help="API provider to use.",
    )
    parser.add_argument("--model", help="Model name / identifier.")
    parser.add_argument(
        "--api-key",
        help=(
            "API key. If omitted, falls back to OPENROUTER_API_KEY, "
            "GITHUB_TOKEN, OPENAI_API_KEY, or ANTHROPIC_API_KEY env vars."
        ),
    )

    # Problem selection
    parser.add_argument(
        "--problems",
        help=(
            "Comma-separated problem IDs or ranges to run, e.g. '1,5,10-20'. "
            "Defaults to all problems."
        ),
    )
    parser.add_argument(
        "--category",
        choices=CATEGORIES,
        help="Run only problems from this category.",
    )
    parser.add_argument(
        "--difficulty",
        choices=["easy", "medium", "hard"],
        help="Run only problems of this difficulty.",
    )

    # Output
    parser.add_argument(
        "--output",
        help="Path for JSON results file. Defaults to results/results_<timestamp>.json.",
    )

    # Config
    parser.add_argument(
        "--config",
        help="Path to a YAML config file. CLI flags override config values.",
    )

    # Modes
    parser.add_argument(
        "--list-problems",
        action="store_true",
        help="Print all problems and exit.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print selected problems without running the benchmark.",
    )

    # Agent options
    parser.add_argument("--max-tokens", type=int, default=4096)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--timeout", type=int, default=60)

    return parser


# ---------------------------------------------------------------------------
# Problem-selection helpers
# ---------------------------------------------------------------------------


def parse_problem_ids(spec: str) -> List[int]:
    """Parse a comma-separated list of IDs / ranges into a list of ints."""
    ids = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-", 1)
            ids.extend(range(int(lo), int(hi) + 1))
        else:
            ids.append(int(part))
    return sorted(set(ids))


def select_problems(args: argparse.Namespace) -> List[dict]:
    """Return the list of problems to run based on CLI arguments."""
    if args.problems:
        ids = parse_problem_ids(args.problems)
        problems = get_problems_by_ids(ids)
    elif args.category:
        problems = get_problems_by_category(args.category)
    else:
        problems = list(REGISTRY)

    if args.difficulty:
        problems = [p for p in problems if p["difficulty"] == args.difficulty]

    return problems


# ---------------------------------------------------------------------------
# Config loading
# ---------------------------------------------------------------------------


def load_config(path: str) -> dict:
    if not HAS_YAML:
        logger.warning("PyYAML not installed; ignoring config file %s.", path)
        return {}
    with open(path) as fh:
        return yaml.safe_load(fh) or {}


def apply_config(args: argparse.Namespace, config: dict) -> argparse.Namespace:
    """Merge config values into *args* (CLI flags take precedence)."""
    for key, value in config.items():
        attr = key.replace("-", "_")
        if getattr(args, attr, None) is None:
            setattr(args, attr, value)
    return args


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------


def build_agent(args: argparse.Namespace):
    """Instantiate and return the appropriate agent."""
    provider = (args.provider or "").lower()
    model = args.model or ""

    # Resolve API key
    api_key = args.api_key
    if not api_key:
        env_map = {
            "openrouter": "OPENROUTER_API_KEY",
            "github": "GITHUB_TOKEN",
            "openai": "OPENAI_API_KEY",
            "anthropic": "ANTHROPIC_API_KEY",
        }
        env_var = env_map.get(provider, "OPENAI_API_KEY")
        api_key = os.environ.get(env_var, "")

    agent_kwargs = dict(
        model=model,
        api_key=api_key,
        max_tokens=args.max_tokens,
        temperature=args.temperature,
        timeout=args.timeout,
    )

    if provider == "openrouter":
        from genebench.harness.openrouter_agent import OpenRouterAgent
        return OpenRouterAgent(**agent_kwargs)
    elif provider == "github":
        from genebench.harness.github_models_agent import GitHubModelsAgent
        return GitHubModelsAgent(**agent_kwargs)
    elif provider == "openai":
        from genebench.harness.openai_agent import OpenAIAgent
        return OpenAIAgent(**agent_kwargs)
    elif provider == "anthropic":
        from genebench.harness.anthropic_agent import AnthropicAgent
        return AnthropicAgent(**agent_kwargs)
    else:
        logger.error("Unknown provider: %r", provider)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Benchmark execution
# ---------------------------------------------------------------------------


def run_benchmark(agent, problems: List[dict], scorer: Scorer) -> List[dict]:
    """Run the agent on all problems and return scored results."""
    results = []
    iterator = tqdm(problems, desc="Running benchmark") if HAS_TQDM else problems

    for problem in iterator:
        raw = agent.run_problem(problem)
        score_info = scorer.score_answer(problem, raw.get("answer", ""))
        result = {
            **raw,
            "category": problem["category"],
            "subcategory": problem["subcategory"],
            "difficulty": problem["difficulty"],
            "question": problem["question"],
            "expected_answer": problem["expected_answer"],
            **score_info,
        }
        results.append(result)
        status = "✓" if score_info["correct"] else "✗"
        logger.info(
            "[%s] Problem %d (%s) – score=%.1f",
            status,
            problem["id"],
            problem["category"],
            score_info["score"],
        )

    return results


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------


def print_problems_table(problems: List[dict]) -> None:
    """Pretty-print problems to stdout."""
    header = f"{'ID':>4}  {'Category':<22} {'Difficulty':<8} {'Subcategory':<25} Question"
    print(header)
    print("-" * 110)
    for p in problems:
        q_short = p["question"][:55].replace("\n", " ") + ("…" if len(p["question"]) > 55 else "")
        print(
            f"{p['id']:>4}  {p['category']:<22} {p['difficulty']:<8} {p['subcategory']:<25} {q_short}"
        )
    print(f"\nTotal: {len(problems)} problems")


def default_output_path() -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"results/results_{ts}.json"


def save_results(results: List[dict], summary: dict, output_path: str) -> None:
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    payload = {"summary": summary, "results": results}
    with open(output_path, "w") as fh:
        json.dump(payload, fh, indent=2, default=str)
    logger.info("Results saved to %s", output_path)


def print_summary(summary: dict) -> None:
    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)
    print(f"Overall score : {summary['overall_score']:.3f}")
    print(f"Correct       : {summary['overall_correct']} / {summary['total_problems']}")
    print("\nBy category:")
    for cat, stats in sorted(summary["by_category"].items()):
        print(
            f"  {cat:<25} {stats['correct']:>3}/{stats['total']:<3} "
            f"({stats['accuracy']*100:.1f}%)"
        )
    print("=" * 60)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Load config file if provided
    if args.config:
        config = load_config(args.config)
        args = apply_config(args, config)

    # --list-problems
    if args.list_problems:
        print_problems_table(REGISTRY)
        sys.exit(0)

    # --dry-run
    if args.dry_run:
        problems = select_problems(args)
        print_problems_table(problems)
        sys.exit(0)

    # Validate required args for a real run
    if not args.provider:
        parser.error("--provider is required (or set in config file).")
    if not args.model:
        parser.error("--model is required (or set in config file).")

    problems = select_problems(args)
    if not problems:
        logger.error("No problems selected. Check --problems / --category filters.")
        sys.exit(1)

    logger.info("Selected %d problem(s) to run.", len(problems))

    agent = build_agent(args)
    scorer = Scorer()

    results = run_benchmark(agent, problems, scorer)
    summary = scorer.score_all(results)
    print_summary(summary)

    output_path = args.output or default_output_path()
    save_results(results, summary, output_path)


if __name__ == "__main__":
    main()
