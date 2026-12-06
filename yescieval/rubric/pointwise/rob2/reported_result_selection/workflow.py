"""RoB 2 D5 workflow (22 August 2019): question order and skip rules."""

from ..workflow import RoB2DomainWorkflow
from . import MultipleEligibleAnalyses, MultipleOutcomeMeasurements, PrespecifiedAnalysis

D5_WORKFLOW = RoB2DomainWorkflow(
    domain_id="D5",
    ordered_rubrics=(
        PrespecifiedAnalysis,
        MultipleOutcomeMeasurements,
        MultipleEligibleAnalyses,
    ),
)
