"""
RoB 2 (22 August 2019, individually randomized parallel-group trials).

Each domain package (randomization ... reported_result_selection) exports its
signalling questions, its workflow and its decision rule. The data models and the
parents `RoB2Rubric`, `RoB2DomainWorkflow` and `RoB2DecisionRule` live in
`yescieval.base`.
Entry point: `RoB2AssessmentRunner().run(evaluation_input, judge)`.
"""

from .runner import (
    DOMAIN_COMPONENTS,
    RoB2AssessmentRunner,
    RoB2DomainRunner,
    RoB2OverallRule,
    RoB2QuestionError,
    UnsupportedRoB2PathError,
    check_effect_of_interest,
)

__all__ = [
    "DOMAIN_COMPONENTS",
    "RoB2AssessmentRunner",
    "RoB2DomainRunner",
    "RoB2OverallRule",
    "RoB2QuestionError",
    "UnsupportedRoB2PathError",
    "check_effect_of_interest",
]
