"""GeneBench: A bioinformatics AI benchmark suite."""

__version__ = "1.0.0"
__author__ = "GeneBench Contributors"

from genebench.problems.registry import REGISTRY
from genebench.evaluators.scorer import Scorer

__all__ = ["REGISTRY", "Scorer"]
