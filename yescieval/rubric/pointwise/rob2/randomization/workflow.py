"""RoB 2 D1 workflow (22 August 2019): question order and skip rules."""

from ..workflow import RoB2DomainWorkflow
from . import AllocationConcealment, BaselineDifferences, RandomSequence

D1_WORKFLOW = RoB2DomainWorkflow(
    domain_id="D1",
    ordered_rubrics=(RandomSequence, AllocationConcealment, BaselineDifferences),
)
