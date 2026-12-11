"""RoB 2 D1 workflow (22 August 2019): question order and skip rules."""

from typing import Literal, Tuple, Type

from .....base import RoB2DomainWorkflow, RoB2Rubric
from .random_sequence import RandomSequence
from .allocation_concealment import AllocationConcealment
from .baseline_differences import BaselineDifferences


class D1Workflow(RoB2DomainWorkflow):
    """Randomization: questions 1.1 to 1.3 are always asked."""

    domain_id: Literal["D1"] = "D1"
    ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = (RandomSequence, AllocationConcealment, BaselineDifferences)
