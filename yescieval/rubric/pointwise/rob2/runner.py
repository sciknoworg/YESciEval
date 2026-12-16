"""
Execution of a RoB 2 assessment: the five domain workflows with one judge, then the overall judgment.

Routing follows the 22 August 2019 parallel-group tool, including the Domain 2
assignment-to-intervention path. Whether a question is asked is decided by the
workflow, not by a judge; skipped questions get an NA result written here.

The parents `RoB2DomainWorkflow` and `RoB2DecisionRule` live in `yescieval.base`; each
domain's workflow (question order and skip rules) and decision rule live in its own
package (e.g. `randomization`).
"""

from typing import Any, Dict, Mapping, Optional

from ....base import (
    Judge,
    Parser,
    RoB2DomainResult,
    RoB2DomainWorkflow,
    RoB2EvaluationInput,
    RoB2Judgment,
    RoB2OverallResult,
    RoB2Rubric,
    RoB2SignalingResponse,
    RoB2SignalingResult,
)
from .randomization import D1DecisionRule, D1Workflow
from .intervention_deviations import D2DecisionRule, D2Workflow
from .missing_outcome_data import D3DecisionRule, D3Workflow
from .outcome_measurement import D4DecisionRule, D4Workflow
from .reported_result_selection import D5DecisionRule, D5Workflow

DOMAIN_COMPONENTS = (
    (D1Workflow(), D1DecisionRule),
    (D2Workflow(), D2DecisionRule),
    (D3Workflow(), D3DecisionRule),
    (D4Workflow(), D4DecisionRule),
    (D5Workflow(), D5DecisionRule),
)


class UnsupportedRoB2PathError(ValueError):
    """The requested RoB 2 path has not been implemented."""


class RoB2QuestionError(RuntimeError):
    """Judging one RoB 2 signalling question failed; the original error is the cause."""


def check_effect_of_interest(evaluation_input: RoB2EvaluationInput) -> None:
    """
    Require the effect of interest that Domain 2 needs.

    Raises `ValueError` if it is missing and `UnsupportedRoB2PathError` for "adherence".
    """
    if evaluation_input.effect_of_interest is None:
        raise ValueError("Domain 2 requires effect_of_interest='assignment'")
    if evaluation_input.effect_of_interest == "adherence":
        # TODO(rob2): Domain 2 adherence-to-intervention path (different questions and rules)
        raise UnsupportedRoB2PathError("Domain 2 adherence-to-intervention is not implemented")


class RoB2DomainRunner:
    """
    Ask the applicable questions of one domain and keep explicit NA records for skipped ones.

    `parser` turns raw judge text (e.g. from HF judges) into a `RoB2SignalingResult`;
    it is not needed for judges that already return one (e.g. `GPTCustomAutoJudge`).
    """

    def __init__(self, parser: Optional[Parser] = None, max_new_tokens: int = 1024):
        """
        Set the optional `parser` for raw judge text and the `max_new_tokens` passed to every judge call.

        Raises `ValueError` if `max_new_tokens` is not a positive integer.
        """
        if not isinstance(max_new_tokens, int) or isinstance(max_new_tokens, bool) or max_new_tokens < 1:
            raise ValueError("max_new_tokens must be a positive integer")
        self.parser = parser
        self.max_new_tokens = max_new_tokens

    def _to_result(self, output: Any, rubric: RoB2Rubric) -> RoB2SignalingResult:
        """Check a response-model instance with `rubric.validate_result()`; parse raw text with the parser."""
        if isinstance(output, rubric.response_model):
            return rubric.validate_result(output)
        if isinstance(output, str):
            if self.parser is None:
                raise ValueError(
                    f"Judge returned raw text for question {rubric.rubric_id}; pass a parser to parse it, "
                    "e.g. RoB2AssessmentRunner(parser=GPTParser(openai_key=...))"
                )
            return self.parser.parse(output, rubric=rubric)
        raise TypeError(
            f"Judge returned {type(output).__name__} for question {rubric.rubric_id}; "
            f"expected {rubric.response_model.__name__} or raw text"
        )

    def run(self,
            workflow: RoB2DomainWorkflow,
            evaluation_input: RoB2EvaluationInput,
            judge: Judge) -> Dict[str, RoB2SignalingResult]:
        """
        Ask the domain's questions in order and return one result per question.

        A question whose applicability rule does not hold is not asked; it gets an NA result.
        Each asked question receives the earlier results of its domain as `prior_results`.
        A judge result that is already a `RoB2SignalingResult` is checked with
        `RoB2Rubric.validate_result()`, also when the judge has already done so; raw text is
        parsed with `parser`, which applies the same check.
        """
        if workflow.domain_id == "D2":
            check_effect_of_interest(evaluation_input)
        results: Dict[str, RoB2SignalingResult] = {}
        for criterion in workflow.ordered_rubrics:
            rubric_id = criterion.declared_rubric_id()
            rule = workflow.applicability.get(rubric_id)
            if rule is not None and not rule.applies(results):
                results[rubric_id] = RoB2SignalingResult(
                    rubric_id=rubric_id,
                    response=RoB2SignalingResponse.NA,
                    rationale="Not applicable: the prerequisite signaling answers do not activate this question.",
                    evidence=[],
                )
                continue
            rubric = criterion(evaluation_input=evaluation_input, prior_results=dict(results))
            try:
                output = judge.judge(rubric, max_new_tokens=self.max_new_tokens)
            except Exception as e:
                raise RoB2QuestionError(f"RoB 2 question {rubric_id} failed: {type(e).__name__}: {e}") from e
            results[rubric_id] = self._to_result(output, rubric)
        return results


class RoB2OverallRule:
    """
    Use each domain's justified final judgment, or its suggested judgment.

    Multiple 'some concerns' domains do not automatically produce 'high'.
    Such a change must be an explicit, justified overall override.
    """

    @staticmethod
    def evaluate(domains: Mapping[str, RoB2DomainResult]) -> RoB2Judgment:
        """Return 'high' if any domain is high, 'low' if all are low, else 'some_concerns'."""
        judgments = [
            domain.final_judgment if domain.final_judgment is not None else domain.suggested_judgment
            for domain in domains.values()
        ]
        if RoB2Judgment.HIGH in judgments:
            return RoB2Judgment.HIGH
        if all(judgment == RoB2Judgment.LOW for judgment in judgments):
            return RoB2Judgment.LOW
        return RoB2Judgment.SOME_CONCERNS


class RoB2AssessmentRunner:
    """Assess one trial result using one judge and deterministic decision rules."""

    def __init__(self, *, parser: Optional[Parser] = None, max_new_tokens: int = 1024):
        """Create the `RoB2DomainRunner` that asks the questions; `parser` and `max_new_tokens` are passed to it."""
        self.domain_runner = RoB2DomainRunner(parser=parser, max_new_tokens=max_new_tokens)

    def run(self, evaluation_input: RoB2EvaluationInput, judge: Judge) -> RoB2OverallResult:
        """
        Run D1-D5 in order and return all signalling results, five domain judgments and the overall judgment.

        Domain 2 always runs, so `effect_of_interest` is checked here, before any judge call.
        """
        check_effect_of_interest(evaluation_input)
        domains = {}
        for workflow, rule in DOMAIN_COMPONENTS:
            results = self.domain_runner.run(workflow, evaluation_input, judge)
            domains[rule.domain_id] = RoB2DomainResult(
                domain_id=rule.domain_id,
                signaling_results=results,
                suggested_judgment=rule.evaluate(results),
            )
        return RoB2OverallResult(domains=domains, suggested_judgment=RoB2OverallRule.evaluate(domains))
