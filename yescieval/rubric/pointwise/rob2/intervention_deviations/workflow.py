"""RoB 2 D2 workflow (22 August 2019): question order and skip rules of the assignment-to-intervention path."""

from typing import Dict, Literal, Tuple, Type

from .....base import ApplicabilityRule, RoB2DomainWorkflow, RoB2Rubric
from .participant_awareness import ParticipantAwareness
from .care_provider_awareness import CareProviderAwareness
from .trial_context_deviations import TrialContextDeviations
from .deviation_outcome_impact import DeviationOutcomeImpact
from .deviation_balance import DeviationBalance
from .appropriate_analysis import AppropriateAnalysis
from .analysis_failure_impact import AnalysisFailureImpact


class D2Workflow(RoB2DomainWorkflow):
    """Deviations from intended interventions (effect of assignment): questions 2.1 to 2.7."""

    domain_id: Literal["D2"] = "D2"
    ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = (
        ParticipantAwareness,
        CareProviderAwareness,
        TrialContextDeviations,
        DeviationOutcomeImpact,
        DeviationBalance,
        AppropriateAnalysis,
        AnalysisFailureImpact,
    )
    applicability: Dict[str, ApplicabilityRule] = {
        "2.3": ApplicabilityRule.when("2.1", "2.2", responses={"Y", "PY", "NI"}),
        "2.4": ApplicabilityRule.when("2.3", responses={"Y", "PY"}),
        "2.5": ApplicabilityRule.when("2.4", responses={"Y", "PY", "NI"}),
        "2.7": ApplicabilityRule.when("2.6", responses={"N", "PN", "NI"}),
    }
