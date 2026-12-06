"""RoB 2 D2 workflow (22 August 2019): question order and skip rules of the assignment-to-intervention path."""

from ..workflow import RoB2DomainWorkflow, _when
from . import (
    AnalysisFailureImpact,
    AppropriateAnalysis,
    CareProviderAwareness,
    DeviationBalance,
    DeviationOutcomeImpact,
    ParticipantAwareness,
    TrialContextDeviations,
)

D2_WORKFLOW = RoB2DomainWorkflow(
    domain_id="D2",
    ordered_rubrics=(
        ParticipantAwareness,
        CareProviderAwareness,
        TrialContextDeviations,
        DeviationOutcomeImpact,
        DeviationBalance,
        AppropriateAnalysis,
        AnalysisFailureImpact,
    ),
    applicability={
        "2.3": _when("2.1", "2.2", responses={"Y", "PY", "NI"}),
        "2.4": _when("2.3", responses={"Y", "PY"}),
        "2.5": _when("2.4", responses={"Y", "PY", "NI"}),
        "2.7": _when("2.6", responses={"N", "PN", "NI"}),
    },
)
