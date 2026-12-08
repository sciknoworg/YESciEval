"""
Execution of one RoB 2 domain workflow.

Routing follows the 22 August 2019 parallel-group tool, including the Domain 2
assignment-to-intervention path. Whether a question is asked is decided by the
workflow, not by a judge; skipped questions get an NA result written here.

The workflow parent `RoB2DomainWorkflow` lives in `yescieval.base`; each domain's
workflow (question order and skip rules) lives in its own directory
(e.g. `randomization/workflow.py`).
"""

from typing import Any, Dict, Optional

from ....base import (
    Judge,
    Parser,
    RoB2DomainWorkflow,
    RoB2EvaluationInput,
    RoB2Rubric,
    RoB2SignalingResponse,
    RoB2SignalingResult,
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
        if not isinstance(max_new_tokens, int) or isinstance(max_new_tokens, bool) or max_new_tokens < 1:
            raise ValueError("max_new_tokens must be a positive integer")
        self.parser = parser
        self.max_new_tokens = max_new_tokens

    def _to_result(self, output: Any, rubric: RoB2Rubric) -> RoB2SignalingResult:
        """Use a response-model instance as is; parse raw text with the parser."""
        if isinstance(output, rubric.response_model):
            return output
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
        A judge result that is already a `RoB2SignalingResult` (validated by the judge, see
        `RoB2Rubric.response_model`) is used as returned; raw text is parsed with `parser`.
        """
        if workflow.domain_id == "D2":
            check_effect_of_interest(evaluation_input)
        results: Dict[str, RoB2SignalingResult] = {}
        for criterion in workflow.ordered_rubrics:
            rubric_id = criterion.model_fields["rubric_id"].default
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
