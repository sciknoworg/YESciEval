"""RoB 2 D2 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import RoB2Judgment, RoB2SignalingResult
from ..decision_rules import _HIGH, _LOW, _NI, _NO, _SEVERITY, _SOME, _YES, _responses, RoB2DecisionRule


class D2DecisionRule(RoB2DecisionRule):
    """Deviations, effect of assignment: official Table 6 (p. 32)."""

    domain_id = "D2"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D2 judgment (worse of the deviations part and the analysis part)."""
        participants, personnel, deviations, outcome, balanced, analysis, impact = _responses("D2", 7, results)
        if participants in _NO and personnel in _NO or deviations in _NO:
            deviations_judgment = _LOW
        elif deviations == _NI or outcome in _NO or balanced in _YES:
            deviations_judgment = _SOME
        else:
            deviations_judgment = _HIGH

        if analysis in _YES:
            analysis_judgment = _LOW
        elif impact in _NO:
            analysis_judgment = _SOME
        else:
            analysis_judgment = _HIGH
        return max((deviations_judgment, analysis_judgment), key=_SEVERITY.__getitem__)
