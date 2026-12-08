"""RoB 2 D1 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import (
    NO_RESPONSES,
    YES_RESPONSES,
    RoB2DecisionRule,
    RoB2Judgment,
    RoB2SignalingResponse,
    RoB2SignalingResult,
)


class D1DecisionRule(RoB2DecisionRule):
    """Randomization: official Figure 1 and Tables 3/4 (pp. 19–20)."""

    domain_id = "D1"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D1 judgment."""
        sequence, concealment, imbalance = RoB2DecisionRule.responses("D1", 3, results)
        if concealment in NO_RESPONSES:
            return RoB2Judgment.HIGH
        if concealment == RoB2SignalingResponse.NI:
            return RoB2Judgment.HIGH if imbalance in YES_RESPONSES else RoB2Judgment.SOME_CONCERNS
        # Figure 1 explicitly resolves the nonrandom-sequence path, including
        # the combination omitted from the abbreviated mapping in Table 4.
        if sequence in NO_RESPONSES or imbalance in YES_RESPONSES:
            return RoB2Judgment.SOME_CONCERNS
        return RoB2Judgment.LOW
