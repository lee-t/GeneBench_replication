"""Central registry of all GeneBench problems."""

from typing import List, Optional

from genebench.problems.sequence_analysis import PROBLEMS as SEQ_PROBLEMS
from genebench.problems.gene_expression import PROBLEMS as EXPR_PROBLEMS
from genebench.problems.variant_analysis import PROBLEMS as VAR_PROBLEMS
from genebench.problems.protein_analysis import PROBLEMS as PROT_PROBLEMS
from genebench.problems.database_queries import PROBLEMS as DB_PROBLEMS
from genebench.problems.tool_usage import PROBLEMS as TOOL_PROBLEMS
from genebench.problems.literature import PROBLEMS as LIT_PROBLEMS

REGISTRY: List[dict] = (
    SEQ_PROBLEMS      # IDs 1-20
    + EXPR_PROBLEMS   # IDs 21-35
    + VAR_PROBLEMS    # IDs 36-50
    + PROT_PROBLEMS   # IDs 51-65
    + DB_PROBLEMS     # IDs 66-80
    + TOOL_PROBLEMS   # IDs 81-93
    + LIT_PROBLEMS    # IDs 94-103
)

_ID_MAP = {p["id"]: p for p in REGISTRY}


def get_problem(problem_id: int) -> Optional[dict]:
    """Return the problem dict with the given ID, or None if not found."""
    return _ID_MAP.get(problem_id)


def get_problems_by_category(category: str) -> List[dict]:
    """Return all problems belonging to the given category."""
    return [p for p in REGISTRY if p["category"] == category]


def get_problems_by_ids(ids: List[int]) -> List[dict]:
    """Return problems matching the given list of IDs (preserves order)."""
    return [_ID_MAP[i] for i in ids if i in _ID_MAP]


CATEGORIES = sorted({p["category"] for p in REGISTRY})
DIFFICULTIES = sorted({p["difficulty"] for p in REGISTRY})
