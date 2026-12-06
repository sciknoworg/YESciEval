"""RoB 2 D1 decision rule (22 August 2019)."""

from typing import Mapping

from .....base import RoB2Judgment, RoB2SignalingResult
from ..decision_rules import _HIGH, _LOW, _NI, _NO, _SOME, _YES, _responses, RoB2DecisionRule


class D1DecisionRule(RoB2DecisionRule):
    """Randomization: official Figure 1 and Tables 3/4 (pp. 19–20)."""

    domain_id = "D1"

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested D1 judgment."""
        sequence, concealment, imbalance = _responses("D1", 3, results)
        if concealment in _NO:
            return _HIGH
        if concealment == _NI:
            return _HIGH if imbalance in _YES else _SOME
        # Figure 1 explicitly resolves the nonrandom-sequence path, including
        # the combination omitted from the abbreviated mapping in Table 4.
        if sequence in _NO or imbalance in _YES:
            return _SOME
        return _LOW
