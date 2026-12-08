"""RoB 2 D5 workflow (22 August 2019): question order and skip rules."""

from typing import Literal, Tuple, Type

from .....base import RoB2DomainWorkflow, RoB2Rubric
from .prespecified_analysis import PrespecifiedAnalysis
from .multiple_outcome_measurements import MultipleOutcomeMeasurements
from .multiple_eligible_analyses import MultipleEligibleAnalyses


class D5Workflow(RoB2DomainWorkflow):
    """Selection of the reported result: questions 5.1 to 5.3 are always asked."""

    domain_id: Literal["D5"] = "D5"
    ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = (
        PrespecifiedAnalysis,
        MultipleOutcomeMeasurements,
        MultipleEligibleAnalyses,
    )
