"""The five RoB 2 domains, in assessment order: their decision rules."""

from .randomization.decision_rule import D1DecisionRule
from .intervention_deviations.decision_rule import D2DecisionRule
from .missing_outcome_data.decision_rule import D3DecisionRule
from .outcome_measurement.decision_rule import D4DecisionRule
from .reported_result_selection.decision_rule import D5DecisionRule

DECISION_RULES = (D1DecisionRule, D2DecisionRule, D3DecisionRule, D4DecisionRule, D5DecisionRule)
