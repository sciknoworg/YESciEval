"""
End-to-end RoB 2 assessment of one fictional trial result.

Run from the repository root:

    python -m examples.rob2_assessment
    python -m examples.rob2_assessment --model gpt-4o-mini

One trial result with two evidence documents goes through the whole pipeline:
22 signalling-question rubrics -> judge -> five domain judgments -> overall
judgment.

Without `--model` no API key is needed: `FakeJudge` answers from the fixed
table `ANSWERS` and does not read the documents. The table shows how the
pipeline works; it is not a reference assessment of the trial.

With `--model` a `GPTCustomAutoJudge` asks the OpenAI model instead, with up to
three attempts per question; nothing else changes. The API key is read from the
environment variable OPENAI_API_KEY.

The last line assesses Domain 1 alone, to show the parts the full assessment is
built from: each domain package exports its signalling questions, its workflow
(`D1Workflow`: question order and skip rules) and its decision rule
(`D1DecisionRule`); `RoB2DomainRunner` asks the questions of one workflow.
With `--model` this asks the model the Domain 1 questions a second time.
"""

import argparse
import os
from typing import Optional

from yescieval import GPTCustomAutoJudge
from yescieval.base import EvidenceDocument, Judge, RoB2EvaluationInput, RoB2OverallResult, RoB2Rubric
from yescieval.rubric.pointwise.rob2 import RoB2AssessmentRunner, RoB2DomainRunner
from yescieval.rubric.pointwise.rob2.randomization import D1DecisionRule, D1Workflow

REPORT = """Fictional trial of drug A versus placebo for chronic knee pain.
Participants were randomized 1:1 using a computer-generated random sequence.
Allocation was concealed by a central web-based randomization service.
Baseline characteristics were similar between the two groups.
Participants were blinded using identical-looking placebo tablets.
Care providers were unaware of group assignment throughout the trial.
All randomized participants were analysed in the group to which they were assigned.
Pain scores at 12 weeks were available for 182 of 200 participants (91%).
Missing data were handled by complete-case analysis; no sensitivity analysis was reported.
The most common reason for dropout was lack of pain relief.
Dropout rates and reasons for dropout were similar in both groups.
Pain was measured with the validated WOMAC pain subscale.
The same questionnaire was used at the same visits in both groups.
Participants, who self-reported pain, remained blinded to their assignment."""

SAP = """Statistical analysis plan, version 1.0.
The primary analysis was prespecified in this plan, finalized before unblinding.
The WOMAC pain subscale at 12 weeks is the only prespecified primary outcome measure."""

# rubric_id -> (response, document_id, quote). NI answers carry no evidence.
# Questions not listed here (2.3, 2.4, 2.5, 2.7, 4.4, 4.5) are skipped by the workflow.
ANSWERS = {
    "1.1": ("Y", "report", "computer-generated random sequence"),
    "1.2": ("Y", "report", "concealed by a central web-based randomization service"),
    "1.3": ("N", "report", "Baseline characteristics were similar between the two groups."),
    "2.1": ("N", "report", "Participants were blinded using identical-looking placebo tablets."),
    "2.2": ("N", "report", "Care providers were unaware of group assignment throughout the trial."),
    "2.6": ("Y", "report", "All randomized participants were analysed in the group to which they were assigned."),
    "3.1": ("N", "report", "Pain scores at 12 weeks were available for 182 of 200 participants (91%)."),
    "3.2": ("PN", "report", "no sensitivity analysis was reported"),
    "3.3": ("PY", "report", "The most common reason for dropout was lack of pain relief."),
    "3.4": ("PY", "report", "The most common reason for dropout was lack of pain relief."),
    "4.1": ("N", "report", "Pain was measured with the validated WOMAC pain subscale."),
    "4.2": ("N", "report", "The same questionnaire was used at the same visits in both groups."),
    "4.3": ("N", "report", "Participants, who self-reported pain, remained blinded to their assignment."),
    "5.1": ("Y", "sap", "The primary analysis was prespecified in this plan, finalized before unblinding."),
    "5.2": ("N", "sap", "The WOMAC pain subscale at 12 weeks is the only prespecified primary outcome measure."),
    "5.3": ("NI", None, None),
}


def make_input() -> RoB2EvaluationInput:
    """One fictional trial result with two evidence documents."""
    return RoB2EvaluationInput(
        study_id="fictional-knee-pain-trial",
        target_outcome="WOMAC pain score, primary analysis",
        intervention="Drug A",
        comparator="Placebo",
        timepoint="12 weeks",
        effect_of_interest="assignment",
        evidence_documents=[
            EvidenceDocument(document_id="report", document_type="primary_report", content=REPORT),
            EvidenceDocument(document_id="sap", document_type="sap", content=SAP),
        ],
    )


class FakeJudge(Judge):
    """
    Answer each signalling question from `ANSWERS`, with no model call.

    Follows the judge contract: returns an instance of `rubric.response_model`,
    validated by the model class and by `rubric.validate_result()`.
    """

    def judge(self, rubric: RoB2Rubric, max_new_tokens: int = 1024):
        response, document_id, quote = ANSWERS[rubric.rubric_id]
        payload = {
            "evidence": [] if response == "NI" else [{"document_id": document_id, "quoted_text": quote}],
            "rationale": "Fixed answer from the example table.",
            "response": response,
        }
        return rubric.validate_result(rubric.response_model.model_validate(payload))


def make_judge(model: Optional[str] = None) -> Judge:
    """Return `FakeJudge` without a model name, otherwise a `GPTCustomAutoJudge` for that OpenAI model."""
    if model is None:
        return FakeJudge()
    judge = GPTCustomAutoJudge(max_attempts=3)
    judge.from_pretrained(model_id=model, token=os.environ.get("OPENAI_API_KEY", ""))
    return judge


def run(evaluation_input: RoB2EvaluationInput, judge: Judge) -> RoB2OverallResult:
    """Run the complete RoB 2 assessment of one trial result."""
    return RoB2AssessmentRunner().run(evaluation_input, judge)


def print_summary(result: RoB2OverallResult) -> None:
    """Print every signalling answer, the five domain judgments and the overall judgment."""
    for domain_id, domain in result.domains.items():
        print(f"{domain_id}: {domain.suggested_judgment.value}")
        for rubric_id, answer in domain.signaling_results.items():
            print(f"  {rubric_id:<4} {answer.response.value:<3} {answer.rationale}")
    print(f"Overall: {result.suggested_judgment.value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RoB 2 assessment of one fictional trial result.")
    parser.add_argument("--model", help="OpenAI model, for example gpt-4o-mini (default: fixed answers, no API key)")
    args = parser.parse_args()
    if args.model and not os.environ.get("OPENAI_API_KEY"):
        parser.error("--model needs the environment variable OPENAI_API_KEY")
    judge = make_judge(args.model)
    result = run(make_input(), judge)
    print_summary(result)
    print()
    print(result.model_dump_json(indent=2))
    print()
    results = RoB2DomainRunner().run(D1Workflow(), make_input(), judge)
    print("Domain 1 alone:", D1DecisionRule.evaluate(results).value)
