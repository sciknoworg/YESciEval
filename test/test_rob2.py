import unittest
from typing import Literal, Tuple, Type
from unittest.mock import MagicMock
from pydantic import ValidationError
from yescieval.base import (ApplicabilityRule, EvidenceDocument, RoB2DomainWorkflow, RoB2EvaluationInput,
                            RoB2Rubric, RoB2SignalingResponse, RoB2SignalingResult)
from yescieval.rubric.pointwise.rob2 import DEFAULT_WORKFLOWS, RoB2DomainRunner, RoB2QuestionError
from yescieval.rubric.pointwise.rob2.randomization import AllocationConcealment, RandomSequence
from yescieval.rubric.pointwise.rob2.randomization.workflow import D1Workflow
from yescieval.rubric.pointwise.rob2.intervention_deviations import ParticipantAwareness
from yescieval.rubric.pointwise.rob2.intervention_deviations.workflow import D2Workflow
from yescieval.rubric.pointwise.rob2.missing_outcome_data.workflow import D3Workflow
from yescieval.rubric.pointwise.rob2.outcome_measurement.workflow import D4Workflow
from yescieval.rubric.pointwise.rob2.reported_result_selection.workflow import D5Workflow

# domain -> (question order, {question: (mode, [(prerequisite question, responses that activate it)])})
EXPECTED_WORKFLOWS = {
    "D1": (["1.1", "1.2", "1.3"], {}),
    "D2": (["2.1", "2.2", "2.3", "2.4", "2.5", "2.6", "2.7"], {
        "2.3": ("any", [("2.1", {"Y", "PY", "NI"}), ("2.2", {"Y", "PY", "NI"})]),
        "2.4": ("any", [("2.3", {"Y", "PY"})]),
        "2.5": ("any", [("2.4", {"Y", "PY", "NI"})]),
        "2.7": ("any", [("2.6", {"N", "PN", "NI"})]),
    }),
    "D3": (["3.1", "3.2", "3.3", "3.4"], {
        "3.2": ("any", [("3.1", {"N", "PN", "NI"})]),
        "3.3": ("any", [("3.2", {"N", "PN"})]),
        "3.4": ("any", [("3.3", {"Y", "PY", "NI"})]),
    }),
    "D4": (["4.1", "4.2", "4.3", "4.4", "4.5"], {
        "4.3": ("all", [("4.1", {"N", "PN", "NI"}), ("4.2", {"N", "PN", "NI"})]),
        "4.4": ("any", [("4.3", {"Y", "PY", "NI"})]),
        "4.5": ("any", [("4.4", {"Y", "PY", "NI"})]),
    }),
    "D5": (["5.1", "5.2", "5.3"], {}),
}


def answer(response: str) -> RoB2SignalingResult:
    return RoB2SignalingResult(response=response, rationale="r", evidence=[])


class TestRoB2DomainWorkflows(unittest.TestCase):

    def test_question_order_and_skip_rules(self):
        for workflow_class in (D1Workflow, D2Workflow, D3Workflow, D4Workflow, D5Workflow):
            workflow = workflow_class()
            with self.subTest(domain=workflow.domain_id):
                order, rules = EXPECTED_WORKFLOWS[workflow.domain_id]
                self.assertIsInstance(workflow, RoB2DomainWorkflow)
                self.assertEqual([c.model_fields["rubric_id"].default for c in workflow.ordered_rubrics], order)
                actual = {
                    rubric_id: (rule.mode, [(c.rubric_id, {r.value for r in c.responses}) for c in rule.conditions])
                    for rubric_id, rule in workflow.applicability.items()
                }
                self.assertEqual(actual, rules)

    def test_instances_do_not_share_skip_rules(self):
        self.assertIsNot(D2Workflow().applicability, D2Workflow().applicability)


class TestRoB2DomainWorkflowContract(unittest.TestCase):

    def test_empty_workflow_is_rejected(self):
        with self.assertRaises(ValidationError):
            RoB2DomainWorkflow(domain_id="D1", ordered_rubrics=())

    def test_empty_workflow_subclass_is_rejected(self):
        class EmptyWorkflow(RoB2DomainWorkflow):
            domain_id: Literal["D1"] = "D1"
            ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = ()

        with self.assertRaises(ValidationError) as context:
            EmptyWorkflow()
        self.assertIn("at least one rubric", str(context.exception))

    def test_duplicate_rubric_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainWorkflow(domain_id="D1", ordered_rubrics=(RandomSequence, RandomSequence))
        self.assertIn("Duplicate workflow rubric ID: 1.1", str(context.exception))

    def test_rubric_of_another_domain_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainWorkflow(domain_id="D1", ordered_rubrics=(RandomSequence, ParticipantAwareness))
        self.assertIn("Rubric 2.1 belongs to a different domain", str(context.exception))

    def test_wrong_domain_id_of_subclass_is_rejected(self):
        with self.assertRaises(ValidationError):
            D1Workflow(domain_id="D2")

    def test_rule_on_a_later_question_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainWorkflow(domain_id="D1", ordered_rubrics=(RandomSequence, AllocationConcealment),
                               applicability={"1.1": ApplicabilityRule.when("1.2", responses={"Y"})})
        self.assertIn("references missing or future prerequisites", str(context.exception))

    def test_rule_for_an_unknown_question_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainWorkflow(domain_id="D1", ordered_rubrics=(RandomSequence, AllocationConcealment),
                               applicability={"9.9": ApplicabilityRule.when("1.1", responses={"Y"})})
        self.assertIn("Applicability contains unknown rubric IDs", str(context.exception))

    def test_unknown_field_is_rejected(self):
        with self.assertRaises(ValidationError):
            D1Workflow(unknown=1)


class TestApplicabilityRule(unittest.TestCase):

    def test_when_builds_one_condition_per_question(self):
        rule = ApplicabilityRule.when("4.1", "4.2", responses={"N", "PN"}, mode="all")
        self.assertEqual(rule.mode, "all")
        self.assertEqual([c.rubric_id for c in rule.conditions], ["4.1", "4.2"])
        for condition in rule.conditions:
            self.assertEqual(condition.responses, {RoB2SignalingResponse.N, RoB2SignalingResponse.PN})

    def test_when_defaults_to_any(self):
        self.assertEqual(ApplicabilityRule.when("2.3", responses={"Y"}).mode, "any")

    def test_when_rejects_an_unknown_response(self):
        with self.assertRaises(ValidationError):
            ApplicabilityRule.when("2.3", responses={"MAYBE"})

    def test_any_applies_if_one_answer_matches(self):
        rule = ApplicabilityRule.when("2.1", "2.2", responses={"Y", "PY", "NI"})
        self.assertTrue(rule.applies({"2.1": answer("N"), "2.2": answer("PY")}))
        self.assertFalse(rule.applies({"2.1": answer("N"), "2.2": answer("PN")}))

    def test_all_applies_only_if_every_answer_matches(self):
        rule = ApplicabilityRule.when("4.1", "4.2", responses={"N", "PN", "NI"}, mode="all")
        self.assertTrue(rule.applies({"4.1": answer("N"), "4.2": answer("NI")}))
        self.assertFalse(rule.applies({"4.1": answer("N"), "4.2": answer("Y")}))

    def test_missing_prerequisite_answer_raises(self):
        rule = ApplicabilityRule.when("2.1", "2.2", responses={"Y"})
        with self.assertRaises(ValueError) as context:
            rule.applies({"2.1": answer("Y")})
        self.assertIn("Missing prerequisite answer: 2.2", str(context.exception))


class TestRoB2DomainRunner(unittest.TestCase):

    def test_judge_error_names_the_question(self):
        evaluation_input = RoB2EvaluationInput(
            study_id="trial", target_outcome="pain", intervention="drug A", comparator="placebo",
            evidence_documents=[EvidenceDocument(document_id="report", document_type="primary_report",
                                                 content="Participants were randomized.")])
        original = ValueError("invalid answer")
        judge = MagicMock()
        judge.judge.side_effect = original
        with self.assertRaises(RoB2QuestionError) as context:
            RoB2DomainRunner().run(DEFAULT_WORKFLOWS["D1"], evaluation_input, judge)
        self.assertIn("1.1", str(context.exception))
        self.assertIs(context.exception.__cause__, original)


if __name__ == "__main__":
    unittest.main()
