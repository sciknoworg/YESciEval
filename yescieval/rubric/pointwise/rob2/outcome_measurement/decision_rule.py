"""RoB 2 D4 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import RoB2Judgment, RoB2SignalingResult
from ..decision_rules import _HIGH, _LOW, _NI, _NO, _SOME, _YES, _responses, RoB2DecisionRule


class D4DecisionRule(RoB2DecisionRule):
    """Outcome measurement: official Table 12 (p. 57)."""

    domain_id = "D4"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D4 judgment."""
        inappropriate, different, aware, possible, likely = _responses("D4", 5, results)
        if inappropriate in _YES or different in _YES:
            return _HIGH
        if aware in _NO or possible in _NO:
            return _SOME if different == _NI else _LOW
        return _SOME if likely in _NO else _HIGH
