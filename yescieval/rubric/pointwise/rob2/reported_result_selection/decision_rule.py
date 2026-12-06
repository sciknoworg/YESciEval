"""RoB 2 D5 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import RoB2Judgment, RoB2SignalingResult
from ..decision_rules import _HIGH, _LOW, _NO, _SOME, _YES, _responses, RoB2DecisionRule


class D5DecisionRule(RoB2DecisionRule):
    """Selection of reported result: official Table 14 (p. 67)."""

    domain_id = "D5"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D5 judgment."""
        planned, outcomes, analyses = _responses("D5", 3, results)
        if outcomes in _YES or analyses in _YES:
            return _HIGH
        if planned in _YES and outcomes in _NO and analyses in _NO:
            return _LOW
        return _SOME
