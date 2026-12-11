"""RoB 2 D5 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import NO_RESPONSES, YES_RESPONSES, RoB2DecisionRule, RoB2Judgment, RoB2SignalingResult


class D5DecisionRule(RoB2DecisionRule):
    """Selection of reported result: official Table 14 (p. 67)."""

    domain_id = "D5"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D5 judgment."""
        planned, outcomes, analyses = RoB2DecisionRule.responses("D5", 3, results)
        if outcomes in YES_RESPONSES or analyses in YES_RESPONSES:
            return RoB2Judgment.HIGH
        if planned in YES_RESPONSES and outcomes in NO_RESPONSES and analyses in NO_RESPONSES:
            return RoB2Judgment.LOW
        return RoB2Judgment.SOME_CONCERNS
