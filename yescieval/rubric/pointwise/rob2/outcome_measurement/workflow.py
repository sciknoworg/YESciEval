"""RoB 2 D4 workflow (22 August 2019): question order and skip rules."""

from ..workflow import RoB2DomainWorkflow, _when
from . import (
    AssessmentCouldBeInfluenced,
    AssessmentLikelyInfluenced,
    AssessorAwareness,
    MeasurementDifference,
    MeasurementMethod,
)

D4_WORKFLOW = RoB2DomainWorkflow(
    domain_id="D4",
    ordered_rubrics=(
        MeasurementMethod,
        MeasurementDifference,
        AssessorAwareness,
        AssessmentCouldBeInfluenced,
        AssessmentLikelyInfluenced,
    ),
    applicability={
        "4.3": _when("4.1", "4.2", responses={"N", "PN", "NI"}, mode="all"),
        "4.4": _when("4.3", responses={"Y", "PY", "NI"}),
        "4.5": _when("4.4", responses={"Y", "PY", "NI"}),
    },
)
