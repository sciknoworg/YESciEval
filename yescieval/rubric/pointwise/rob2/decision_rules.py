"""
Deterministic *suggested* RoB 2 domain judgments.

Source: the official 22 August 2019 guidance for individually randomized,
parallel-group trials, Tables 3/4, 6, 10, 12 and 14 and Figures 1, 2, 4, 5, 7:
https://drive.google.com/file/d/19R9savfPdCHC8XLz2iiMvL_71lPJERWK/view

These rules encode the published decision logic, not clinical interpretation of
trial evidence. Domain 2 evaluates the effect of assignment to intervention.
Human overrides belong in the assessment record, never in this rules engine.

This module holds the parent class and the shared helpers; each domain's rule
lives in its own directory (e.g. `randomization/decision_rule.py`).
"""

from typing import Mapping, Tuple

from ....base import RoB2Judgment, RoB2SignalingResponse, RoB2SignalingResult

_YES = frozenset((RoB2SignalingResponse.Y, RoB2SignalingResponse.PY))
_NO = frozenset((RoB2SignalingResponse.N, RoB2SignalingResponse.PN))
_NI = RoB2SignalingResponse.NI
_LOW = RoB2Judgment.LOW
_SOME = RoB2Judgment.SOME_CONCERNS
_HIGH = RoB2Judgment.HIGH
_SEVERITY = {_LOW: 0, _SOME: 1, _HIGH: 2}


def _responses(domain_id: str,
               count: int,
               results: Mapping[str, RoB2SignalingResult]) -> Tuple[RoB2SignalingResponse, ...]:
    """Responses to questions <n>.1 ... <n>.<count>, in order (NA for skipped questions)."""
    number = domain_id[1:]
    return tuple(results[f"{number}.{index}"].response for index in range(1, count + 1))


class RoB2DecisionRule:
    """
    Parent of the five RoB 2 domain decision rules.

    Each subclass sets `domain_id` and implements `evaluate`, which returns the suggested
    judgment of its domain from that domain's signalling results.
    """

    domain_id: str

    @staticmethod
    def evaluate(results: Mapping[str, RoB2SignalingResult]) -> RoB2Judgment:
        """Return the suggested judgment of this domain."""
        raise NotImplementedError
