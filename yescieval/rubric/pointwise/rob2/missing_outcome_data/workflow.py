"""RoB 2 D3 workflow (22 August 2019): question order and skip rules."""

from ..workflow import RoB2DomainWorkflow, _when
from . import (
    EvidenceNoMissingDataBias,
    MissingnessCouldDepend,
    MissingnessLikelyDepended,
    OutcomeDataAvailability,
)

D3_WORKFLOW = RoB2DomainWorkflow(
    domain_id="D3",
    ordered_rubrics=(
        OutcomeDataAvailability,
        EvidenceNoMissingDataBias,
        MissingnessCouldDepend,
        MissingnessLikelyDepended,
    ),
    applicability={
        "3.2": _when("3.1", responses={"N", "PN", "NI"}),
        "3.3": _when("3.2", responses={"N", "PN"}),
        "3.4": _when("3.3", responses={"Y", "PY", "NI"}),
    },
)
