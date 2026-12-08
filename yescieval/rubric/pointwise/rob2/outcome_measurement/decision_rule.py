"""RoB 2 D4 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import (
    NO_RESPONSES,
    YES_RESPONSES,
    RoB2DecisionRule,
    RoB2Judgment,
    RoB2SignalingResponse,
    RoB2SignalingResult,
)


class D4DecisionRule(RoB2DecisionRule):
    """Outcome measurement: official Table 12 (p. 57)."""

    domain_id = "D4"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D4 judgment."""
        inappropriate, different, aware, possible, likely = RoB2DecisionRule.responses("D4", 5, results)
        if inappropriate in YES_RESPONSES or different in YES_RESPONSES:
            return RoB2Judgment.HIGH
        if aware in NO_RESPONSES or possible in NO_RESPONSES:
            return RoB2Judgment.SOME_CONCERNS if different == RoB2SignalingResponse.NI else RoB2Judgment.LOW
        return RoB2Judgment.SOME_CONCERNS if likely in NO_RESPONSES else RoB2Judgment.HIGH
