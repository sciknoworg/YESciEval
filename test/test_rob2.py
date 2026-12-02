import unittest
from unittest.mock import MagicMock
from yescieval.base import EvidenceDocument, RoB2EvaluationInput
from yescieval.rubric.pointwise.rob2 import DEFAULT_WORKFLOWS, RoB2DomainRunner, RoB2QuestionError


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
