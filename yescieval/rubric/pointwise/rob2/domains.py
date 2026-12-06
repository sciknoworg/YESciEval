"""The five RoB 2 domains, in assessment order: their decision rules and workflows."""

from typing import Dict

from .randomization.decision_rule import D1DecisionRule
from .intervention_deviations.decision_rule import D2DecisionRule
from .missing_outcome_data.decision_rule import D3DecisionRule
from .outcome_measurement.decision_rule import D4DecisionRule
from .reported_result_selection.decision_rule import D5DecisionRule
from .randomization.workflow import D1_WORKFLOW
from .intervention_deviations.workflow import D2_WORKFLOW
from .missing_outcome_data.workflow import D3_WORKFLOW
from .outcome_measurement.workflow import D4_WORKFLOW
from .reported_result_selection.workflow import D5_WORKFLOW
from .workflow import RoB2DomainWorkflow

DECISION_RULES = (D1DecisionRule, D2DecisionRule, D3DecisionRule, D4DecisionRule, D5DecisionRule)
DEFAULT_WORKFLOWS: Dict[str, RoB2DomainWorkflow] = {
    "D1": D1_WORKFLOW,
    "D2": D2_WORKFLOW,
    "D3": D3_WORKFLOW,
    "D4": D4_WORKFLOW,
    "D5": D5_WORKFLOW,
}
