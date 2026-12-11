"""RoB 2 D4 workflow (22 August 2019): question order and skip rules."""

from typing import Dict, Literal, Tuple, Type

from .....base import ApplicabilityRule, RoB2DomainWorkflow, RoB2Rubric
from .measurement_method import MeasurementMethod
from .measurement_difference import MeasurementDifference
from .assessor_awareness import AssessorAwareness
from .assessment_could_be_influenced import AssessmentCouldBeInfluenced
from .assessment_likely_influenced import AssessmentLikelyInfluenced


class D4Workflow(RoB2DomainWorkflow):
    """Measurement of the outcome: questions 4.1 to 4.5."""

    domain_id: Literal["D4"] = "D4"
    ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = (
        MeasurementMethod,
        MeasurementDifference,
        AssessorAwareness,
        AssessmentCouldBeInfluenced,
        AssessmentLikelyInfluenced,
    )
    applicability: Dict[str, ApplicabilityRule] = {
        "4.3": ApplicabilityRule.when("4.1", "4.2", responses={"N", "PN", "NI"}, mode="all"),
        "4.4": ApplicabilityRule.when("4.3", responses={"Y", "PY", "NI"}),
        "4.5": ApplicabilityRule.when("4.4", responses={"Y", "PY", "NI"}),
    }
