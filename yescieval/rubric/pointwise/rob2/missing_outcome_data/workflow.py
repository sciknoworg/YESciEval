"""RoB 2 D3 workflow (22 August 2019): question order and skip rules."""

from typing import Dict, Literal, Tuple, Type

from .....base import ApplicabilityRule, RoB2DomainWorkflow, RoB2Rubric
from .outcome_data_availability import OutcomeDataAvailability
from .evidence_no_missing_data_bias import EvidenceNoMissingDataBias
from .missingness_could_depend import MissingnessCouldDepend
from .missingness_likely_depended import MissingnessLikelyDepended


class D3Workflow(RoB2DomainWorkflow):
    """Missing outcome data: questions 3.1 to 3.4."""

    domain_id: Literal["D3"] = "D3"
    ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = (
        OutcomeDataAvailability,
        EvidenceNoMissingDataBias,
        MissingnessCouldDepend,
        MissingnessLikelyDepended,
    )
    applicability: Dict[str, ApplicabilityRule] = {
        "3.2": ApplicabilityRule.when("3.1", responses={"N", "PN", "NI"}),
        "3.3": ApplicabilityRule.when("3.2", responses={"N", "PN"}),
        "3.4": ApplicabilityRule.when("3.3", responses={"Y", "PY", "NI"}),
    }
