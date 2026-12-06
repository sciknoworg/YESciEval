"""RoB 2 D3 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import RoB2Judgment, RoB2SignalingResult
from ..decision_rules import _HIGH, _LOW, _NO, _SOME, _YES, _responses, RoB2DecisionRule


class D3DecisionRule(RoB2DecisionRule):
    """Missing outcome data: official Table 10 (p. 47)."""

    domain_id = "D3"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D3 judgment."""
        complete, evidence, possible, likely = _responses("D3", 4, results)
        if complete in _YES or evidence in _YES or possible in _NO:
            return _LOW
        return _SOME if likely in _NO else _HIGH
