"""RoB 2 D3 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import NO_RESPONSES, YES_RESPONSES, RoB2DecisionRule, RoB2Judgment, RoB2SignalingResult


class D3DecisionRule(RoB2DecisionRule):
    """Missing outcome data: official Table 10 (p. 47)."""

    domain_id = "D3"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D3 judgment."""
        complete, evidence, possible, likely = RoB2DecisionRule.responses("D3", 4, results)
        if complete in YES_RESPONSES or evidence in YES_RESPONSES or possible in NO_RESPONSES:
            return RoB2Judgment.LOW
        return RoB2Judgment.SOME_CONCERNS if likely in NO_RESPONSES else RoB2Judgment.HIGH
