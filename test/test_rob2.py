import unittest
from itertools import product
from typing import Literal, Tuple, Type
from unittest.mock import MagicMock
from pydantic import ValidationError
from yescieval.base import (ApplicabilityRule, EvidenceDocument, Judge, RoB2DecisionRule, RoB2DomainResult,
                            RoB2DomainWorkflow, RoB2EvaluationInput, RoB2Judgment, RoB2OverallResult, RoB2Rubric,
                            RoB2SignalingResult)
from yescieval.base.rob2 import fill_slots
from yescieval.rubric.pointwise.rob2 import (DOMAIN_COMPONENTS, RoB2AssessmentRunner, RoB2DomainRunner,
                                             RoB2OverallRule, RoB2QuestionError, UnsupportedRoB2PathError,
                                             check_effect_of_interest)
from yescieval.rubric.pointwise.rob2 import (intervention_deviations, missing_outcome_data, outcome_measurement,
                                             randomization, reported_result_selection)
from yescieval.rubric.pointwise.rob2.randomization import (AllocationConcealment, D1DecisionRule, D1Workflow,
                                                           RandomSequence)
from yescieval.rubric.pointwise.rob2.intervention_deviations import D2DecisionRule, D2Workflow, ParticipantAwareness
from yescieval.rubric.pointwise.rob2.missing_outcome_data import D3DecisionRule, D3Workflow
from yescieval.rubric.pointwise.rob2.outcome_measurement import D4DecisionRule, D4Workflow
from yescieval.rubric.pointwise.rob2.reported_result_selection import D5DecisionRule, D5Workflow

# Official values: RoB 2 guidance for individually randomized, parallel-group trials; "p." is its printed page.
ASKED = "Y PY PN N NI"       # section 1.1, p. 3
ANY = "Y PY PN N NI NA"      # NA: the question was not asked
LOW, SOME, HIGH = "low", "some_concerns", "high"

DOMAINS = {
    "D1": (randomization, D1Workflow, D1DecisionRule),
    "D2": (intervention_deviations, D2Workflow, D2DecisionRule),
    "D3": (missing_outcome_data, D3Workflow, D3DecisionRule),
    "D4": (outcome_measurement, D4Workflow, D4DecisionRule),
    "D5": (reported_result_selection, D5Workflow, D5DecisionRule),
}

# Boxes 4, 6, 8, 10 and 11 (pp. 17, 28, 45, 54, 63): question -> (response options, condition for asking it)
OFFICIAL_QUESTIONS = {
    "D1": {"1.1": (ASKED, None), "1.2": (ASKED, None), "1.3": (ASKED, None)},
    "D2": {
        "2.1": (ASKED, None),
        "2.2": (ASKED, None),
        "2.3": (ASKED, ("any", ["2.1", "2.2"], "Y PY NI")),
        "2.4": (ASKED, ("any", ["2.3"], "Y PY")),
        "2.5": (ASKED, ("any", ["2.4"], "Y PY NI")),
        "2.6": (ASKED, None),
        "2.7": (ASKED, ("any", ["2.6"], "N PN NI")),
    },
    "D3": {
        "3.1": (ASKED, None),
        "3.2": ("Y PY PN N", ("any", ["3.1"], "N PN NI")),
        "3.3": (ASKED, ("any", ["3.2"], "N PN")),
        "3.4": (ASKED, ("any", ["3.3"], "Y PY NI")),
    },
    "D4": {
        "4.1": (ASKED, None),
        "4.2": (ASKED, None),
        "4.3": (ASKED, ("all", ["4.1", "4.2"], "N PN NI")),
        "4.4": (ASKED, ("any", ["4.3"], "Y PY NI")),
        "4.5": (ASKED, ("any", ["4.4"], "Y PY NI")),
    },
    "D5": {"5.1": (ASKED, None), "5.2": (ASKED, None), "5.3": (ASKED, None)},
}
# Answer paths these conditions allow, counted by hand (D2: 781 * 17).
OFFICIAL_PATH_COUNTS = {"D1": 125, "D2": 13277, "D3": 110, "D4": 493, "D5": 125}


def either(cells, *rest):
    """The two cases of a Table 6 row "Either 2.1 or 2.2 Y/PY/NI"."""
    return [(cells, ANY, *rest), (ANY, cells, *rest)]


# Table 4, p. 20 (1.1, 1.2, 1.3)
OFFICIAL_D1 = [
    ("Y PY NI", "Y PY", "N PN NI", LOW),
    ("Y PY", "Y PY", "Y PY", SOME),
    ("N PN NI", "Y PY", "Y PY", SOME),
    (ANY, "NI", "N PN NI", SOME),
    (ANY, "NI", "Y PY", HIGH),
    (ANY, "N PN", ANY, HIGH),
    ("N PN", "Y PY", "N PN NI", SOME),      # not in Table 4: Figure 1, p. 20, and Table 3, p. 19
]
# Table 6, p. 32, part 1 (2.1 to 2.5)
OFFICIAL_D2_PART1 = [
    ("N PN", "N PN", "NA", "NA", "NA", LOW),
    *either("Y PY NI", "N PN", "NA", "NA", LOW),
    *either("Y PY NI", "NI", "NA", "NA", SOME),
    *either("Y PY NI", "Y PY", "N PN", "NA", SOME),
    *either("Y PY NI", "Y PY", "Y PY NI", "Y PY", SOME),
    *either("Y PY NI", "Y PY", "Y PY NI", "N PN NI", HIGH),
]
# Table 6, p. 32, part 2 (2.6, 2.7)
OFFICIAL_D2_PART2 = [
    ("Y PY", "NA", LOW),
    ("N PN NI", "N PN", SOME),
    ("N PN NI", "Y PY NI", HIGH),
]
# Table 10, p. 47 (3.1 to 3.4)
OFFICIAL_D3 = [
    ("Y PY", "NA", "NA", "NA", LOW),
    ("N PN NI", "Y PY", "NA", "NA", LOW),
    ("N PN NI", "N PN", "N PN", "NA", LOW),
    ("N PN NI", "N PN", "Y PY NI", "N PN", SOME),
    ("N PN NI", "N PN", "Y PY NI", "Y PY NI", HIGH),
]
# Table 12, p. 57 (4.1 to 4.5)
OFFICIAL_D4 = [
    ("N PN NI", "N PN", "N PN", "NA", "NA", LOW),
    ("N PN NI", "N PN", "Y PY NI", "N PN", "NA", LOW),
    ("N PN NI", "N PN", "Y PY NI", "Y PY NI", "N PN", SOME),
    ("N PN NI", "N PN", "Y PY NI", "Y PY NI", "Y PY NI", HIGH),
    ("N PN NI", "NI", "N PN", "NA", "NA", SOME),
    ("N PN NI", "NI", "Y PY NI", "N PN", "NA", SOME),
    ("N PN NI", "NI", "Y PY NI", "Y PY NI", "N PN", SOME),
    ("N PN NI", "NI", "Y PY NI", "Y PY NI", "Y PY NI", HIGH),
    ("Y PY", ANY, ANY, ANY, ANY, HIGH),
    (ANY, "Y PY", ANY, ANY, ANY, HIGH),
]
# Table 14, p. 67 (5.1, 5.2, 5.3); the last two rows are "Either 5.2 or 5.3 Y/PY"
OFFICIAL_D5 = [
    ("Y PY", "N PN", "N PN", LOW),
    ("N PN NI", "N PN", "N PN", SOME),
    (ANY, "N PN", "NI", SOME),
    (ANY, "NI", "N PN", SOME),
    (ANY, "NI", "NI", SOME),
    (ANY, "Y PY", ANY, HIGH),
    (ANY, ANY, "Y PY", HIGH),
]
OFFICIAL_TABLES = {"D1": OFFICIAL_D1, "D3": OFFICIAL_D3, "D4": OFFICIAL_D4, "D5": OFFICIAL_D5}


def table_judgment(rows, responses):
    """The judgment of the rows that match these answers; None if no row matches or the rows disagree."""
    found = {row[-1] for row in rows if all(response in cells.split() for response, cells in zip(responses, row))}
    return found.pop() if len(found) == 1 else None


def official_overall(judgments):
    """Table 1, p. 4; Table 6 combines its two parts by the same criteria."""
    if HIGH in judgments:
        return HIGH
    return SOME if SOME in judgments else LOW


def official_judgment(domain_id, responses):
    if domain_id != "D2":
        return table_judgment(OFFICIAL_TABLES[domain_id], responses)
    parts = (table_judgment(OFFICIAL_D2_PART1, responses[:5]), table_judgment(OFFICIAL_D2_PART2, responses[5:]))
    return None if None in parts else official_overall(parts)


def official_paths(domain_id):
    """Every answer path of OFFICIAL_QUESTIONS: {question: answer}, NA for a question that is not asked."""
    paths = [{}]
    for rubric_id, (options, condition) in OFFICIAL_QUESTIONS[domain_id].items():
        extended = []
        for path in paths:
            asked = True
            if condition is not None:
                mode, earlier, leading = condition
                asked = (any if mode == "any" else all)(path[key] in leading.split() for key in earlier)
            extended.extend({**path, rubric_id: option} for option in (options.split() if asked else ["NA"]))
        paths = extended
    return paths


# Project wording of the prompt; the option definitions follow section 1.1, p. 3.
PROMPT_OPTIONS = {
    "Y": "Y (Yes) — Firm evidence in the documents supports a Yes answer to this question.",
    "PY": "PY (Probably yes) — There is no firm evidence, but what the documents report about the trial supports "
          "a reasonable judgment of Yes.",
    "PN": "PN (Probably no) — There is no firm evidence, but what the documents report about the trial supports "
          "a reasonable judgment of No.",
    "N": "N (No) — Firm evidence in the documents supports a No answer to this question.",
    "NI": "NI (No information) — Only when both hold: the documents report too little to judge Probably yes or "
          "Probably no, and in the circumstances of the trial it would be unreasonable to answer Probably yes or "
          "Probably no.",
}

# One complete assessment: the answer to each question the judge is asked; the other six must be skipped.
ASSESSMENT_ANSWERS = {
    "1.1": "Y", "1.2": "Y", "1.3": "N",
    "2.1": "N", "2.2": "N", "2.6": "Y",
    "3.1": "N", "3.2": "PN", "3.3": "PY", "3.4": "PN",
    "4.1": "N", "4.2": "N", "4.3": "N",
    "5.1": "Y", "5.2": "N", "5.3": "NI",
}
ASSESSMENT_SKIPPED = ["2.3", "2.4", "2.5", "2.7", "4.4", "4.5"]
ASSESSMENT_JUDGMENTS = {"D1": LOW, "D2": LOW, "D3": SOME, "D4": LOW, "D5": SOME}

QUOTE = "Participants were randomized."
QUESTIONS = {criterion.declared_rubric_id(): criterion
             for _, workflow, _ in DOMAINS.values() for criterion in workflow().ordered_rubrics}


def make_input(**fields) -> RoB2EvaluationInput:
    values = dict(
        study_id="trial", target_outcome="pain", intervention="drug A", comparator="placebo",
        evidence_documents=[EvidenceDocument(document_id="report", document_type="primary_report", content=QUOTE)],
    )
    return RoB2EvaluationInput(**{**values, **fields})


def question(rubric_id: str, **fields) -> RoB2Rubric:
    return QUESTIONS[rubric_id](**{"evaluation_input": make_input(), **fields})


def answer(response: str, rubric_id=None) -> RoB2SignalingResult:
    return RoB2SignalingResult(rubric_id=rubric_id, response=response, rationale="r", evidence=[])


def judged(response: str) -> RoB2SignalingResult:
    """A judge's answer: one quote unless the answer is NI, and no `rubric_id` (the runner sets it)."""
    evidence = [] if response == "NI" else [{"document_id": "report", "quoted_text": QUOTE}]
    return RoB2SignalingResult(response=response, rationale="r", evidence=evidence)


def domain_result(domain_id: str, suggested: str, **fields) -> RoB2DomainResult:
    values = dict(domain_id=domain_id, suggested_judgment=suggested, signaling_results={})
    return RoB2DomainResult(**{**values, **fields})


def block(prompt: str, tag: str) -> str:
    return prompt.split(f"<{tag}>\n")[1].split(f"\n</{tag}>")[0]


class TableJudge(Judge):
    """Answer each question from a table (rubric_id -> answer or ready output) and record every call."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.asked = []
        self.prior = {}
        self.max_new_tokens = set()

    def judge(self, rubric, max_new_tokens=150):
        self.asked.append(rubric.rubric_id)
        self.prior[rubric.rubric_id] = list(rubric.prior_results)
        self.max_new_tokens.add(max_new_tokens)
        response = self.responses[rubric.rubric_id]
        return judged(response) if response in ANY.split() else response


class TestRoB2Questions(unittest.TestCase):

    def test_questions_options_and_skip_rules(self):
        self.assertEqual(list(QUESTIONS), [key for questions in OFFICIAL_QUESTIONS.values() for key in questions])
        for domain_id, questions in OFFICIAL_QUESTIONS.items():
            workflow = DOMAINS[domain_id][1]()
            with self.subTest(domain=domain_id):
                self.assertEqual(workflow.domain_id, domain_id)
                self.assertEqual([c.declared_rubric_id() for c in workflow.ordered_rubrics], list(questions))
                expected = {
                    rubric_id: (condition[0], [(earlier, set(condition[2].split())) for earlier in condition[1]])
                    for rubric_id, (_, condition) in questions.items() if condition is not None
                }
                actual = {
                    rubric_id: (rule.mode, [(c.rubric_id, {r.value for r in c.responses}) for c in rule.conditions])
                    for rubric_id, rule in workflow.applicability.items()
                }
                self.assertEqual(actual, expected)
            for rubric_id, (options, _) in questions.items():
                with self.subTest(question=rubric_id):
                    rubric = question(rubric_id)
                    self.assertEqual(rubric.rob2_domain_id, domain_id)
                    self.assertEqual([response.value for response in rubric.ordered_responses()], options.split())

    def test_declared_rubric_id_needs_no_instance(self):
        self.assertEqual(RandomSequence.declared_rubric_id(), "1.1")
        self.assertIsNone(RoB2Rubric.declared_rubric_id())


class TestRoB2Prompts(unittest.TestCase):

    def test_system_prompt_options_and_output_order(self):
        # Box 8, p. 45: 3.2 has no NI option.
        for rubric_id, options, count in (("2.1", ASKED.split(), "five"), ("3.2", "Y PY PN N".split(), "four")):
            with self.subTest(question=rubric_id):
                prompt = question(rubric_id).verbalize_system_prompt()
                expected = [PROMPT_OPTIONS[option] for option in options] + [f"Choose exactly one of these {count}."]
                self.assertEqual(" ".join(block(prompt, "Response-Options").split()), " ".join(expected))
                self.assertEqual(
                    block(prompt, "Response-Format"),
                    'Return a single JSON object and nothing else:\n'
                    '{"evidence": [{"document_id": "<id>", "quoted_text": "<verbatim>"}],\n'
                    ' "rationale": "<2-5 sentences>",\n'
                    ' "response": ' + " | ".join(f'"{option}"' for option in options) + "}",
                )

    def test_user_prompt_with_prior_results_and_repeated_question(self):
        prior = {"2.1": question("2.1").validate_result(judged("PY"))}
        rubric = question("2.3", evaluation_input=make_input(effect_of_interest="assignment"), prior_results=prior)
        self.assertEqual(
            rubric.verbalize_user_prompt(),
            "<assessment-frame>\n"
            "Study: trial\n"
            "Target outcome: pain\n"
            "Timepoint: not specified\n"
            "Intervention: drug A\n"
            "Comparator: placebo\n"
            "Effect of interest: assignment\n"
            "</assessment-frame>\n"
            "\n"
            "<evidence-documents>\n"
            '<document id="report" type="primary_report">\n'
            "Participants were randomized.\n"
            "</document>\n"
            "</evidence-documents>\n"
            "\n"
            "<prior-results>\n"
            '{"2.1":{"rubric_id":"2.1","evidence":[{"document_id":"report","quoted_text":"Participants were '
            'randomized."}],"rationale":"r","response":"PY"}}\n'
            "</prior-results>\n"
            "\n"
            "<signalling-question>\n"
            "2.3: Were there deviations from the intended intervention that arose because of the trial context?\n"
            "</signalling-question>",
        )

    def test_braces_in_a_slot_value_or_a_document_do_not_break_the_prompt(self):
        self.assertEqual(fill_slots('{"key": {a}} {b}', {"a": "{b}", "b": "2"}), '{"key": {b}} 2')
        content = 'Results {question} in {"table": [1, 2]}.'
        documents = [EvidenceDocument(document_id="report", document_type="primary_report", content=content)]
        prompt = question("1.1", evaluation_input=make_input(evidence_documents=documents)).verbalize_user_prompt()
        self.assertIn(f"\n{content}\n</document>", prompt)
        self.assertTrue(prompt.endswith("\n1.1: Was the allocation sequence random?\n</signalling-question>"))


class TestRoB2Results(unittest.TestCase):

    def test_validate_result_follows_the_official_options(self):
        for questions in OFFICIAL_QUESTIONS.values():
            for rubric_id, (options, _) in questions.items():
                rubric = question(rubric_id)
                for response in ANY.split():
                    with self.subTest(question=rubric_id, response=response):
                        if response in options.split():
                            self.assertEqual(rubric.validate_result(judged(response)).response.value, response)
                            continue
                        with self.assertRaises(ValueError) as context:
                            rubric.validate_result(judged(response))
                        self.assertIn(f"Response {response} is not allowed for {rubric_id}", str(context.exception))

    def test_validate_result_sets_the_rubric_id_and_needs_evidence_unless_ni(self):
        given = judged("PY")
        self.assertEqual(question("1.2").validate_result(given).rubric_id, "1.2")
        self.assertIsNone(given.rubric_id)
        with self.assertRaises(ValueError) as context:
            question("1.1").validate_result(answer("Y"))
        self.assertIn("Response Y for 1.1 requires at least one evidence entry", str(context.exception))
        self.assertEqual(question("1.1").validate_result(answer("NI")).evidence, [])

    def test_result_order_and_json_schema(self):
        self.assertEqual(list(judged("Y").model_dump()), ["rubric_id", "evidence", "rationale", "response"])
        schema = RoB2SignalingResult.model_json_schema()
        self.assertEqual(list(schema["properties"]), ["evidence", "rationale", "response"])
        self.assertEqual(schema["required"], ["evidence", "rationale", "response"])
        self.assertEqual(schema["properties"]["response"]["enum"], ASKED.split())

    def test_input_needs_text_and_unique_documents(self):
        for field in ("study_id", "target_outcome", "intervention", "comparator", "evidence_documents"):
            with self.subTest(field=field):
                with self.assertRaises(ValidationError):
                    make_input(**{field: [] if field == "evidence_documents" else " "})
        with self.assertRaises(ValidationError):
            EvidenceDocument(document_id="report", document_type="primary_report", content=" ")
        document = EvidenceDocument(document_id="report", document_type="primary_report", content="text")
        with self.assertRaises(ValidationError) as context:
            make_input(evidence_documents=[document, document])
        self.assertIn("Evidence document IDs must be unique", str(context.exception))

    def test_domain_result_keys_match_the_rubric_id_and_the_domain(self):
        results = {"1.1": answer("Y", "1.1"), "1.2": answer("Y", "1.2")}
        self.assertEqual(list(domain_result("D1", LOW, signaling_results=results).signaling_results), ["1.1", "1.2"])
        cases = [
            ({"1.1": answer("Y", "1.2")}, "Signaling result key 1.1 does not match its rubric_id 1.2"),
            ({"1.1": answer("Y")}, "Signaling result key 1.1 does not match its rubric_id None"),
            ({"2.1": answer("N", "2.1")}, "Signaling result 2.1 does not belong to domain D1"),
        ]
        for results, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(ValidationError) as context:
                    domain_result("D1", LOW, signaling_results=results)
                self.assertIn(message, str(context.exception))

    def test_changed_judgment_needs_a_rationale(self):
        # Section 1.2.4, p. 4
        for rationale in (None, " "):
            with self.assertRaises(ValidationError):
                domain_result("D1", LOW, final_judgment=HIGH, override_rationale=rationale)
        changed = domain_result("D1", LOW, final_judgment=HIGH, override_rationale="Large baseline imbalance.")
        self.assertEqual(changed.final_judgment, RoB2Judgment.HIGH)
        self.assertEqual(domain_result("D1", LOW, final_judgment=LOW).final_judgment, RoB2Judgment.LOW)

    def test_overall_result_needs_the_five_domains_under_their_own_keys(self):
        # p. 2: each of the five domains is mandatory.
        domains = {domain_id: domain_result(domain_id, LOW) for domain_id in DOMAINS}
        self.assertEqual(list(RoB2OverallResult(domains=domains, suggested_judgment=LOW).domains), list(DOMAINS))
        four = {domain_id: domain for domain_id, domain in domains.items() if domain_id != "D3"}
        swapped = {**domains, "D1": domains["D2"], "D2": domains["D1"]}
        for wrong in (four, swapped):
            with self.assertRaises(ValidationError):
                RoB2OverallResult(domains=wrong, suggested_judgment=LOW)


class TestRoB2Workflows(unittest.TestCase):

    def test_each_domain_package_exports_its_questions_workflow_and_decision_rule(self):
        for domain_id, (package, workflow, rule) in DOMAINS.items():
            with self.subTest(domain=domain_id):
                exported = {name: getattr(package, name) for name in package.__all__}
                self.assertIs(exported.pop(f"{domain_id}Workflow"), workflow)
                self.assertIs(exported.pop(f"{domain_id}DecisionRule"), rule)
                self.assertTrue(issubclass(workflow, RoB2DomainWorkflow))
                self.assertEqual(len(exported), len(OFFICIAL_QUESTIONS[domain_id]))
                self.assertEqual(set(exported.values()), set(workflow().ordered_rubrics))

    def test_registry_pairs_each_workflow_with_the_rule_of_its_domain_in_order(self):
        self.assertEqual([(type(workflow), rule) for workflow, rule in DOMAIN_COMPONENTS],
                         [(workflow, rule) for _, workflow, rule in DOMAINS.values()])
        for (workflow, rule), domain_id in zip(DOMAIN_COMPONENTS, DOMAINS):
            with self.subTest(domain=domain_id):
                self.assertTrue(issubclass(rule, RoB2DecisionRule))
                self.assertEqual((workflow.domain_id, rule.domain_id), (domain_id, domain_id))

    def test_invalid_workflow_definitions_are_rejected(self):
        class EmptyWorkflow(RoB2DomainWorkflow):
            domain_id: Literal["D1"] = "D1"
            ordered_rubrics: Tuple[Type[RoB2Rubric], ...] = ()

        two = (RandomSequence, AllocationConcealment)
        later = {"1.1": ApplicabilityRule.when("1.2", responses={"Y"})}
        unknown = {"9.9": ApplicabilityRule.when("1.1", responses={"Y"})}
        cases = [
            (RoB2DomainWorkflow, dict(domain_id="D1", ordered_rubrics=()), ""),
            (EmptyWorkflow, {}, "at least one rubric"),
            (RoB2DomainWorkflow, dict(domain_id="D1", ordered_rubrics=(RoB2Rubric,)), "nonblank rubric ID"),
            (RoB2DomainWorkflow, dict(domain_id="D1", ordered_rubrics=(RandomSequence, RandomSequence)),
             "Duplicate workflow rubric ID: 1.1"),
            (RoB2DomainWorkflow, dict(domain_id="D1", ordered_rubrics=(RandomSequence, ParticipantAwareness)),
             "Rubric 2.1 belongs to a different domain"),
            (RoB2DomainWorkflow, dict(domain_id="D1", ordered_rubrics=two, applicability=later),
             "references missing or future prerequisites"),
            (RoB2DomainWorkflow, dict(domain_id="D1", ordered_rubrics=two, applicability=unknown),
             "Applicability contains unknown rubric IDs"),
            (D1Workflow, dict(domain_id="D2"), ""),
            (D1Workflow, dict(unknown=1), ""),
        ]
        for index, (workflow, fields, message) in enumerate(cases):
            with self.subTest(case=index, message=message):
                with self.assertRaises(ValidationError) as context:
                    workflow(**fields)
                self.assertIn(message, str(context.exception))

    def test_any_and_all_conditions(self):
        either_aware = ApplicabilityRule.when("2.1", "2.2", responses={"Y", "PY", "NI"})      # Box 6, p. 28
        self.assertEqual(either_aware.mode, "any")
        self.assertTrue(either_aware.applies({"2.1": answer("N"), "2.2": answer("PY")}))
        self.assertFalse(either_aware.applies({"2.1": answer("N"), "2.2": answer("PN")}))
        both = ApplicabilityRule.when("4.1", "4.2", responses={"N", "PN", "NI"}, mode="all")  # Box 10, p. 54
        self.assertTrue(both.applies({"4.1": answer("N"), "4.2": answer("NI")}))
        self.assertFalse(both.applies({"4.1": answer("N"), "4.2": answer("Y")}))

    def test_missing_prerequisite_and_unknown_response_are_rejected(self):
        with self.assertRaises(ValueError) as context:
            ApplicabilityRule.when("2.1", "2.2", responses={"Y"}).applies({"2.1": answer("Y")})
        self.assertIn("Missing prerequisite answer: 2.2", str(context.exception))
        with self.assertRaises(ValidationError):
            ApplicabilityRule.when("2.3", responses={"MAYBE"})


class TestRoB2Rules(unittest.TestCase):

    def test_every_official_answer_path_gets_the_judgment_of_the_official_table(self):
        for domain_id, (_, _, rule) in DOMAINS.items():
            with self.subTest(domain=domain_id):
                paths = official_paths(domain_id)
                self.assertEqual(len(paths), OFFICIAL_PATH_COUNTS[domain_id])
                different = []
                for path in paths:
                    expected = official_judgment(domain_id, tuple(path.values()))
                    actual = rule.evaluate({key: answer(response) for key, response in path.items()}).value
                    if actual != expected:
                        different.append(f"{' '.join(path.values())}: {actual}, official {expected}")
                self.assertEqual(different, [])

    def test_overall_judgment_for_every_combination_of_domain_judgments(self):
        # Table 1, p. 4
        for judgments in product((LOW, SOME, HIGH), repeat=5):
            domains = {key: domain_result(key, judgment) for key, judgment in zip(DOMAINS, judgments)}
            with self.subTest(judgments=judgments):
                self.assertEqual(RoB2OverallRule.evaluate(domains).value, official_overall(judgments))

    def test_changed_domain_judgment_is_used_for_the_overall_judgment(self):
        # Section 1.2.1, pp. 3-4
        domains = {domain_id: domain_result(domain_id, LOW) for domain_id in DOMAINS}
        domains["D4"] = domain_result("D4", LOW, final_judgment=HIGH, override_rationale="Unblinded assessors.")
        self.assertEqual(RoB2OverallRule.evaluate(domains), RoB2Judgment.HIGH)


class TestRoB2Runners(unittest.TestCase):

    def test_check_effect_of_interest(self):
        # Section 1.3, p. 5; only the assignment path (Box 6) is implemented.
        self.assertIsNone(check_effect_of_interest(make_input(effect_of_interest="assignment")))
        with self.assertRaises(ValueError) as context:
            check_effect_of_interest(make_input())
        self.assertNotIsInstance(context.exception, UnsupportedRoB2PathError)
        with self.assertRaises(UnsupportedRoB2PathError):
            check_effect_of_interest(make_input(effect_of_interest="adherence"))

    def test_both_runners_check_the_effect_of_interest_before_any_judge_call(self):
        for effect, error in ((None, ValueError), ("adherence", UnsupportedRoB2PathError)):
            evaluation_input = make_input(effect_of_interest=effect)
            judge = TableJudge(ASSESSMENT_ANSWERS)
            with self.subTest(effect=effect):
                with self.assertRaises(error):
                    RoB2DomainRunner().run(D2Workflow(), evaluation_input, judge)
                with self.assertRaises(error):
                    RoB2AssessmentRunner().run(evaluation_input, judge)
                self.assertEqual(judge.asked, [])

    def test_every_official_answer_path_is_asked_and_skipped_as_the_boxes_say(self):
        runner = RoB2DomainRunner()
        evaluation_input = make_input(effect_of_interest="assignment")
        for domain_id, (_, workflow_class, _) in DOMAINS.items():
            workflow = workflow_class()
            with self.subTest(domain=domain_id):
                failures = []
                for path in official_paths(domain_id):
                    judge = TableJudge(path)
                    asked = [rubric_id for rubric_id, response in path.items() if response != "NA"]
                    try:
                        results = runner.run(workflow, evaluation_input, judge)
                    except Exception as e:
                        failures.append(f"{' '.join(path.values())}: {type(e).__name__}: {e}")
                        continue
                    returned = {rubric_id: result.response.value for rubric_id, result in results.items()}
                    if judge.asked != asked or returned != path:
                        failures.append(f"{' '.join(path.values())}: asked {judge.asked}, returned {returned}")
                self.assertEqual(failures, [])

    def test_each_question_receives_the_earlier_results_of_its_domain(self):
        judge = TableJudge({"2.1": "N", "2.2": "N", "2.6": "N", "2.7": "PN"})
        RoB2DomainRunner(max_new_tokens=300).run(D2Workflow(), make_input(effect_of_interest="assignment"), judge)
        self.assertEqual(judge.prior, {
            "2.1": [],
            "2.2": ["2.1"],
            "2.6": ["2.1", "2.2", "2.3", "2.4", "2.5"],
            "2.7": ["2.1", "2.2", "2.3", "2.4", "2.5", "2.6"],
        })
        self.assertEqual(judge.max_new_tokens, {300})

    def test_result_returned_as_a_model_is_checked_with_validate_result(self):
        results = RoB2DomainRunner().run(D1Workflow(), make_input(), TableJudge({"1.1": "Y", "1.2": "Y", "1.3": "N"}))
        self.assertEqual([result.rubric_id for result in results.values()], ["1.1", "1.2", "1.3"])
        cases = [
            (D3Workflow, {"3.1": "N", "3.2": "NI"}, "Response NI is not allowed for 3.2"),      # Box 8, p. 45
            (D1Workflow, {"1.1": answer("Y")}, "Response Y for 1.1 requires at least one evidence entry"),
        ]
        for workflow, responses, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(ValueError) as context:
                    RoB2DomainRunner().run(workflow(), make_input(), TableJudge(responses))
                self.assertIn(message, str(context.exception))

    def test_judge_error_names_the_question(self):
        original = ValueError("invalid answer")
        judge = MagicMock()
        judge.judge.side_effect = original
        with self.assertRaises(RoB2QuestionError) as context:
            RoB2DomainRunner().run(D1Workflow(), make_input(), judge)
        self.assertIn("1.1", str(context.exception))
        self.assertIs(context.exception.__cause__, original)

    def test_raw_text_needs_a_parser_and_other_output_is_rejected(self):
        with self.assertRaises(ValueError) as context:
            RoB2DomainRunner().run(D1Workflow(), make_input(), TableJudge({"1.1": "The answer is yes."}))
        self.assertIn("Judge returned raw text for question 1.1", str(context.exception))
        with self.assertRaises(TypeError):
            RoB2DomainRunner().run(D1Workflow(), make_input(), TableJudge({"1.1": {"response": "Y"}}))
        parser = MagicMock()
        parser.parse.side_effect = lambda output, rubric: rubric.validate_result(judged(output.split()[-1]))
        judge = TableJudge({"1.1": "answer: Y", "1.2": "answer: PY", "1.3": "answer: N"})
        results = RoB2DomainRunner(parser=parser).run(D1Workflow(), make_input(), judge)
        self.assertEqual([result.response.value for result in results.values()], ["Y", "PY", "N"])

    def test_complete_assessment_with_a_fake_judge(self):
        judge = TableJudge(ASSESSMENT_ANSWERS)
        result = RoB2AssessmentRunner().run(make_input(effect_of_interest="assignment"), judge)

        self.assertIsInstance(result, RoB2OverallResult)
        self.assertEqual(judge.asked, list(ASSESSMENT_ANSWERS))
        self.assertEqual(list(result.domains), list(DOMAINS))
        responses = {
            rubric_id: signaling_result.response.value
            for domain in result.domains.values()
            for rubric_id, signaling_result in domain.signaling_results.items()
        }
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

    def test_assessment_continues_after_a_high_domain(self):
        # Section 2.4, p. 7; Table 4: 1.2 N gives High.
        judge = TableJudge({**ASSESSMENT_ANSWERS, "1.2": "N"})
        result = RoB2AssessmentRunner().run(make_input(effect_of_interest="assignment"), judge)
        self.assertEqual(result.domains["D1"].suggested_judgment, RoB2Judgment.HIGH)
        self.assertEqual(judge.asked, list(ASSESSMENT_ANSWERS))
        self.assertEqual(result.suggested_judgment, RoB2Judgment.HIGH)


if __name__ == "__main__":
    unittest.main()
