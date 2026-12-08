"""The five RoB 2 domains, in assessment order: their decision rules and workflows."""

from typing import Dict

from .randomization.decision_rule import D1DecisionRule
from .intervention_deviations.decision_rule import D2DecisionRule
from .missing_outcome_data.decision_rule import D3DecisionRule
from .outcome_measurement.decision_rule import D4DecisionRule
from .reported_result_selection.decision_rule import D5DecisionRule
from .randomization.workflow import D1Workflow
from .intervention_deviations.workflow import D2Workflow
from .missing_outcome_data.workflow import D3Workflow
from .outcome_measurement.workflow import D4Workflow
from .reported_result_selection.workflow import D5Workflow
from ....base import RoB2DomainWorkflow

DECISION_RULES = (D1DecisionRule, D2DecisionRule, D3DecisionRule, D4DecisionRule, D5DecisionRule)
# Instantiated here, at import, so that an invalid workflow definition fails before any judge call.
DEFAULT_WORKFLOWS: Dict[str, RoB2DomainWorkflow] = {
    "D1": D1Workflow(),
    "D2": D2Workflow(),
    "D3": D3Workflow(),
    "D4": D4Workflow(),
    "D5": D5Workflow(),
}
