"""RoB 2 D2 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import (
    NO_RESPONSES,
    YES_RESPONSES,
    RoB2DecisionRule,
    RoB2Judgment,
    RoB2SignalingResponse,
    RoB2SignalingResult,
)


class D2DecisionRule(RoB2DecisionRule):
    """Deviations, effect of assignment: official Table 6 (p. 32)."""

    domain_id = "D2"
    # Order of the judgments, to pick the worse of two.
    _SEVERITY = {RoB2Judgment.LOW: 0, RoB2Judgment.SOME_CONCERNS: 1, RoB2Judgment.HIGH: 2}

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D2 judgment (worse of the deviations part and the analysis part)."""
        participants, personnel, deviations, outcome, balanced, analysis, impact = RoB2DecisionRule.responses(
            "D2", 7, results
        )
        if participants in NO_RESPONSES and personnel in NO_RESPONSES or deviations in NO_RESPONSES:
            deviations_judgment = RoB2Judgment.LOW
        elif deviations == RoB2SignalingResponse.NI or outcome in NO_RESPONSES or balanced in YES_RESPONSES:
            deviations_judgment = RoB2Judgment.SOME_CONCERNS
        else:
            deviations_judgment = RoB2Judgment.HIGH

        if analysis in YES_RESPONSES:
            analysis_judgment = RoB2Judgment.LOW
        elif impact in NO_RESPONSES:
            analysis_judgment = RoB2Judgment.SOME_CONCERNS
        else:
            analysis_judgment = RoB2Judgment.HIGH
        return max((deviations_judgment, analysis_judgment), key=D2DecisionRule._SEVERITY.__getitem__)
