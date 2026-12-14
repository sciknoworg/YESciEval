import unittest
from typing import Literal, Optional, Tuple, Type
from unittest.mock import MagicMock
from pydantic import ValidationError
from yescieval.base import (NO_RESPONSES, YES_RESPONSES, ApplicabilityRule, EvidenceDocument, RoB2DecisionRule,
                            RoB2DomainResult, RoB2DomainWorkflow, RoB2EvaluationInput, RoB2Judgment,
                            RoB2OverallResult, RoB2Rubric, RoB2SignalingResponse, RoB2SignalingResult)
from yescieval.rubric.pointwise.rob2 import (DOMAIN_COMPONENTS, RoB2AssessmentRunner, RoB2DomainRunner,
                                             RoB2QuestionError)
from yescieval.rubric.pointwise.rob2 import (intervention_deviations, missing_outcome_data, outcome_measurement,
                                             randomization, reported_result_selection)
from yescieval.rubric.pointwise.rob2.randomization import (AllocationConcealment, D1DecisionRule, D1Workflow,
                                                           RandomSequence)
from yescieval.rubric.pointwise.rob2.intervention_deviations import D2DecisionRule, D2Workflow, ParticipantAwareness
from yescieval.rubric.pointwise.rob2.missing_outcome_data import D3DecisionRule, D3Workflow
from yescieval.rubric.pointwise.rob2.outcome_measurement import D4DecisionRule, D4Workflow
from yescieval.rubric.pointwise.rob2.reported_result_selection import D5DecisionRule, D5Workflow

# domain -> (domain package, number of signalling questions)
DOMAIN_PACKAGES = {
    "D1": (randomization, 3),
    "D2": (intervention_deviations, 7),
    "D3": (missing_outcome_data, 4),
    "D4": (outcome_measurement, 5),
    "D5": (reported_result_selection, 3),
}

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


# rule -> one case per branch of the rule: (answers to <n>.1, <n>.2, ... in order, expected judgment)
EXPECTED_JUDGMENTS = {
    D1DecisionRule: [
        ("Y N N", "high"),                # allocation not concealed
        ("Y NI Y", "high"),               # no information on concealment, baseline imbalance
        ("Y NI N", "some_concerns"),      # no information on concealment, no imbalance
        ("N Y N", "some_concerns"),       # concealed, sequence not random
        ("Y Y PY", "some_concerns"),      # concealed, baseline imbalance
        ("Y PY NI", "low"),
    ],
    D2DecisionRule: [
        ("N N NA NA NA Y NA", "low"),               # nobody aware, appropriate analysis
        ("Y PY PN NA NA Y NA", "low"),              # aware, no deviations
        ("Y Y NI NA NA Y NA", "some_concerns"),     # no information on deviations
        ("Y Y Y PN NA Y NA", "some_concerns"),      # deviations did not affect the outcome
        ("Y Y Y Y PY Y NA", "some_concerns"),       # deviations balanced between groups
        ("Y Y Y Y N Y NA", "high"),                 # deviations affected the outcome and were not balanced
        ("N N NA NA NA N PN", "some_concerns"),     # inappropriate analysis without substantial impact
        ("N N NA NA NA N Y", "high"),               # inappropriate analysis with substantial impact
        ("N N NA NA NA NI NI", "high"),
        ("Y Y Y Y N N N", "high"),                  # the worse of the two parts
    ],
    D3DecisionRule: [
        ("Y NA NA NA", "low"),                      # data available for nearly all participants
        ("N Y NA NA", "low"),                       # evidence that the result was not biased
        ("N N N NA", "low"),                        # missingness could not depend on the true value
        ("N N Y N", "some_concerns"),
        ("N N Y Y", "high"),
        ("N N NI NI", "high"),
    ],
    D4DecisionRule: [
        ("Y N NA NA NA", "high"),                   # inappropriate measurement method
        ("N Y NA NA NA", "high"),                   # measurement could have differed between groups
        ("N N N NA NA", "low"),                     # assessors not aware
        ("N NI N NA NA", "some_concerns"),          # assessors not aware, no information on 4.2
        ("N N Y N NA", "low"),                      # assessment could not be influenced
        ("N NI Y PN NA", "some_concerns"),
        ("N N Y Y N", "some_concerns"),             # influence possible but not likely
        ("N N Y Y Y", "high"),
        ("N N NI NI NI", "high"),
    ],
    D5DecisionRule: [
        ("Y Y N", "high"),                          # selected from multiple outcome measurements
        ("Y N PY", "high"),                         # selected from multiple analyses
        ("Y N N", "low"),
        ("PY PN PN", "low"),
        ("N N N", "some_concerns"),                 # analysis not prespecified
        ("Y NI N", "some_concerns"),
        ("Y N NI", "some_concerns"),
    ],
}

# One complete assessment: the answer a judge gives to each question it is asked.
# The questions not listed (2.3, 2.4, 2.5, 2.7, 4.4, 4.5) must be skipped by the workflows.
ASSESSMENT_ANSWERS = {
    "1.1": "Y", "1.2": "Y", "1.3": "N",
    "2.1": "N", "2.2": "N", "2.6": "Y",
    "3.1": "N", "3.2": "PN", "3.3": "PY", "3.4": "PN",
    "4.1": "N", "4.2": "N", "4.3": "N",
    "5.1": "Y", "5.2": "N", "5.3": "NI",
}
ASSESSMENT_SKIPPED = ["2.3", "2.4", "2.5", "2.7", "4.4", "4.5"]
ASSESSMENT_JUDGMENTS = {"D1": "low", "D2": "low", "D3": "some_concerns", "D4": "low", "D5": "some_concerns"}


def make_input(**fields) -> RoB2EvaluationInput:
    return RoB2EvaluationInput(
        study_id="trial", target_outcome="pain", intervention="drug A", comparator="placebo",
        evidence_documents=[EvidenceDocument(document_id="report", document_type="primary_report",
                                             content="Participants were randomized.")],
        **fields)


def answer(response: str, rubric_id: Optional[str] = None) -> RoB2SignalingResult:
    return RoB2SignalingResult(rubric_id=rubric_id, response=response, rationale="r", evidence=[])


def judged(response: str) -> RoB2SignalingResult:
    """A judge's answer: one quote for every answer except NI, and no `rubric_id` (the runner sets it)."""
    evidence = [] if response == "NI" else [{"document_id": "report", "quoted_text": "Participants were randomized."}]
    return RoB2SignalingResult(response=response, rationale="r", evidence=evidence)


def judge_answering(responses: dict) -> MagicMock:
    """A judge that answers each question from `responses` (rubric_id -> answer or ready result)."""
    def judge(rubric, max_new_tokens):
        response = responses[rubric.rubric_id]
        return judged(response) if isinstance(response, str) else response

    mock = MagicMock()
    mock.judge.side_effect = judge
    return mock


def answers(domain_id: str, responses: str) -> dict:
    """Results of one domain, e.g. answers("D3", "N Y NA NA") -> {"3.1": N, "3.2": Y, "3.3": NA, "3.4": NA}."""
    return {f"{domain_id[1:]}.{index}": answer(response) for index, response in enumerate(responses.split(), start=1)}


class TestRoB2DomainPackages(unittest.TestCase):

    def test_each_domain_package_exports_its_questions_workflow_and_decision_rule(self):
        for domain_id, (package, question_count) in DOMAIN_PACKAGES.items():
            with self.subTest(domain=domain_id):
                exported = {name: getattr(package, name) for name in package.__all__}
                workflow = exported.pop(f"{domain_id}Workflow")
                rule = exported.pop(f"{domain_id}DecisionRule")
                self.assertTrue(issubclass(workflow, RoB2DomainWorkflow))
                self.assertTrue(issubclass(rule, RoB2DecisionRule))
                self.assertEqual(rule.domain_id, domain_id)
                self.assertEqual(len(exported), question_count)
                self.assertEqual(set(exported.values()), set(workflow().ordered_rubrics))


class TestRoB2DecisionRules(unittest.TestCase):

    def test_rules_follow_the_parent_contract(self):
        for index, rule in enumerate(EXPECTED_JUDGMENTS, start=1):
            with self.subTest(rule=rule.__name__):
                self.assertTrue(issubclass(rule, RoB2DecisionRule))
                self.assertEqual(rule.domain_id, f"D{index}")

    def test_suggested_judgments(self):
        for rule, cases in EXPECTED_JUDGMENTS.items():
            for responses, expected in cases:
                with self.subTest(rule=rule.__name__, responses=responses):
                    judgment = rule.evaluate(answers(rule.domain_id, responses))
                    self.assertIsInstance(judgment, RoB2Judgment)
                    self.assertEqual(judgment.value, expected)

    def test_parent_rule_is_not_implemented(self):
        with self.assertRaises(NotImplementedError):
            RoB2DecisionRule.evaluate({})

    def test_responses_are_returned_in_question_order(self):
        results = {"3.2": answer("Y"), "3.1": answer("N"), "3.4": answer("NA"), "3.3": answer("PN")}
        self.assertEqual(
            RoB2DecisionRule.responses("D3", 4, results),
            (RoB2SignalingResponse.N, RoB2SignalingResponse.Y, RoB2SignalingResponse.PN, RoB2SignalingResponse.NA),
        )

    def test_responses_require_every_question_of_the_domain(self):
        with self.assertRaises(KeyError):
            RoB2DecisionRule.responses("D3", 4, answers("D3", "N Y"))

    def test_yes_and_no_response_groups(self):
        self.assertEqual(YES_RESPONSES, {RoB2SignalingResponse.Y, RoB2SignalingResponse.PY})
        self.assertEqual(NO_RESPONSES, {RoB2SignalingResponse.N, RoB2SignalingResponse.PN})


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


class TestRoB2RubricClass(unittest.TestCase):

    def test_declared_rubric_id_needs_no_instance(self):
        # Box 4, p. 17: "1.1 Was the allocation sequence random?"; Box 6, p. 28: "2.1. Were participants aware ...".
        self.assertEqual(RandomSequence.declared_rubric_id(), "1.1")
        self.assertEqual(ParticipantAwareness.declared_rubric_id(), "2.1")

    def test_parent_class_declares_no_rubric_id(self):
        self.assertIsNone(RoB2Rubric.declared_rubric_id())

    def test_workflow_rejects_a_question_class_without_rubric_id(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainWorkflow(domain_id="D1", ordered_rubrics=(RoB2Rubric,))
        self.assertIn("must declare a nonblank rubric ID", str(context.exception))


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
        original = ValueError("invalid answer")
        judge = MagicMock()
        judge.judge.side_effect = original
        with self.assertRaises(RoB2QuestionError) as context:
            RoB2DomainRunner().run(D1Workflow(), make_input(), judge)
        self.assertIn("1.1", str(context.exception))
        self.assertIs(context.exception.__cause__, original)

    def test_result_returned_as_a_model_gets_the_rubric_id_of_its_question(self):
        results = RoB2DomainRunner().run(D1Workflow(), make_input(),
                                         judge_answering({"1.1": "Y", "1.2": "Y", "1.3": "N"}))
        self.assertEqual({key: result.rubric_id for key, result in results.items()},
                         {"1.1": "1.1", "1.2": "1.2", "1.3": "1.3"})

    def test_result_returned_as_a_model_is_checked_against_the_question(self):
        # Box 8, p. 45: the response options of 3.2 are NA/Y/PY/PN/N. It is the only question without NI.
        with self.assertRaises(ValueError) as context:
            RoB2DomainRunner().run(D3Workflow(), make_input(), judge_answering({"3.1": "N", "3.2": "NI"}))
        self.assertIn("Response NI is not allowed for 3.2", str(context.exception))

    def test_result_returned_as_a_model_needs_evidence_unless_it_is_ni(self):
        # Project rule (RoB2Rubric.validate_result), not an official RoB 2 rule.
        with self.assertRaises(ValueError) as context:
            RoB2DomainRunner().run(D1Workflow(), make_input(), judge_answering({"1.1": answer("Y")}))
        self.assertIn("Response Y for 1.1 requires at least one evidence entry", str(context.exception))
        results = RoB2DomainRunner().run(D1Workflow(), make_input(),
                                         judge_answering({"1.1": answer("NI"), "1.2": "Y", "1.3": "N"}))
        self.assertEqual(results["1.1"].response, RoB2SignalingResponse.NI)


class TestRoB2DomainResult(unittest.TestCase):
    # Boxes 4 and 6 (pp. 17-18, 28-29): questions 1.1 to 1.3 belong to Domain 1, questions 2.1 to 2.7 to Domain 2.

    def test_results_under_their_own_rubric_id_are_accepted(self):
        results = {"1.1": answer("Y", "1.1"), "1.2": answer("Y", "1.2"), "1.3": answer("N", "1.3")}
        result = RoB2DomainResult(domain_id="D1", signaling_results=results, suggested_judgment="low")
        self.assertEqual(list(result.signaling_results), ["1.1", "1.2", "1.3"])

    def test_key_that_differs_from_the_rubric_id_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainResult(domain_id="D1", signaling_results={"1.1": answer("Y", "1.2")},
                             suggested_judgment="low")
        self.assertIn("Signaling result key 1.1 does not match its rubric_id 1.2", str(context.exception))

    def test_result_without_rubric_id_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainResult(domain_id="D1", signaling_results={"1.1": answer("Y")}, suggested_judgment="low")
        self.assertIn("Signaling result key 1.1 does not match its rubric_id None", str(context.exception))

    def test_question_of_another_domain_is_rejected(self):
        with self.assertRaises(ValidationError) as context:
            RoB2DomainResult(domain_id="D1", signaling_results={"2.1": answer("N", "2.1")},
                             suggested_judgment="low")
        self.assertIn("Signaling result 2.1 does not belong to domain D1", str(context.exception))


class TestRoB2DomainComponents(unittest.TestCase):

    def test_registry_pairs_each_workflow_with_the_rule_of_its_domain_in_order(self):
        self.assertEqual([workflow.domain_id for workflow, _ in DOMAIN_COMPONENTS], ["D1", "D2", "D3", "D4", "D5"])
        for workflow, rule in DOMAIN_COMPONENTS:
            with self.subTest(domain=workflow.domain_id):
                self.assertIsInstance(workflow, RoB2DomainWorkflow)
                self.assertTrue(issubclass(rule, RoB2DecisionRule))
                self.assertEqual(rule.domain_id, workflow.domain_id)
        self.assertEqual(
            [(type(workflow), rule) for workflow, rule in DOMAIN_COMPONENTS],
            [(D1Workflow, D1DecisionRule), (D2Workflow, D2DecisionRule), (D3Workflow, D3DecisionRule),
             (D4Workflow, D4DecisionRule), (D5Workflow, D5DecisionRule)],
        )


class TestRoB2AssessmentRunner(unittest.TestCase):

    def test_complete_assessment_with_a_fake_judge(self):
        judge = judge_answering(ASSESSMENT_ANSWERS)
        result = RoB2AssessmentRunner().run(make_input(effect_of_interest="assignment"), judge)

        self.assertIsInstance(result, RoB2OverallResult)
        # Only the applicable questions reach the judge, in workflow order.
        asked = [call.args[0].rubric_id for call in judge.judge.call_args_list]
        self.assertEqual(asked, list(ASSESSMENT_ANSWERS))
        self.assertEqual(list(result.domains), ["D1", "D2", "D3", "D4", "D5"])
        responses = {
            rubric_id: signaling_result.response.value
            for domain in result.domains.values()
            for rubric_id, signaling_result in domain.signaling_results.items()
        }
        # Every one of the 22 questions has a result; the skipped ones are NA.
        self.assertEqual(responses, {**ASSESSMENT_ANSWERS, **dict.fromkeys(ASSESSMENT_SKIPPED, "NA")})
        for rubric_id in ASSESSMENT_SKIPPED:
            skipped = result.domains[f"D{rubric_id[0]}"].signaling_results[rubric_id]
            self.assertEqual(skipped.rubric_id, rubric_id)
            self.assertEqual(skipped.evidence, [])
        self.assertEqual(
            {domain_id: domain.suggested_judgment.value for domain_id, domain in result.domains.items()},
            ASSESSMENT_JUDGMENTS,
        )
        self.assertEqual(result.suggested_judgment, RoB2Judgment.SOME_CONCERNS)


if __name__ == "__main__":
    unittest.main()
