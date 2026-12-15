RoB 2 Assessment
================

An assessment has two parts:

1. A judge answers the **signalling questions** of RoB 2 from the documents of the trial.
   Each signalling question is one rubric (see `RoB 2 Rubrics <rob2_rubrics.html>`_).
2. Fixed decision rules compute a suggested judgment for each of the **five domains** and an
   **overall** judgment from these answers.

One assessment covers **one trial result for one target outcome**: one trial, one outcome and
one comparison of an intervention with a comparator.

.. code-block:: python

    import os

    from yescieval import GPTCustomAutoJudge
    from yescieval.base import EvidenceDocument, RoB2EvaluationInput
    from yescieval.rubric.pointwise.rob2 import RoB2AssessmentRunner

    # Step 1: Describe the trial result and give the documents of the trial
    evaluation_input = RoB2EvaluationInput(
        study_id="knee-pain-trial",
        target_outcome="WOMAC pain score",
        intervention="Drug A",
        comparator="Placebo",
        timepoint="12 weeks",
        effect_of_interest="assignment",
        evidence_documents=[
            EvidenceDocument(document_id="report", document_type="primary_report", content="Full text of the trial report."),
            EvidenceDocument(document_id="protocol", document_type="protocol", content="Full text of the trial protocol."),
        ],
    )

    # Step 2: Load a judge
    judge = GPTCustomAutoJudge(max_attempts=3)
    judge.from_pretrained(model_id="gpt-4o-mini", token=os.environ["OPENAI_API_KEY"])

    # Step 3: Run the assessment
    result = RoB2AssessmentRunner().run(evaluation_input, judge)

    print("Overall:", result.suggested_judgment.value)
    for domain_id, domain in result.domains.items():
        print(domain_id, domain.suggested_judgment.value)

.. note::

    A judge that returns raw text (for example ``AutoJudge``) needs a parser:
    ``RoB2AssessmentRunner(parser=GPTParser(openai_key=...))``.


Conditional questions and effect of interest
--------------------------------------------

Some questions are asked only after certain answers to earlier questions of the same domain (column
*Asked* in `RoB 2 Rubrics <rob2_rubrics.html>`_). A question that is not asked gets the response ``NA``, so a complete assessment has a
result for each of the 22 questions.

Domain 2 depends on the effect of interest. Set ``effect_of_interest="assignment"`` (effect of assignment
to intervention); the questions for the effect of adhering to intervention (``"adherence"``) are not available.


Domain and overall judgments
----------------------------

A judgment is ``low``, ``some_concerns`` or ``high``. The decision rule of each domain follows the
algorithm of the official guidance (Tables 4, 6, 10, 12 and 14). The overall judgment follows Table 1:
``high`` if any domain is ``high``, ``low`` if all domains are ``low``, and ``some_concerns`` otherwise.

.. code-block:: python

    print(result.suggested_judgment.value)                # overall judgment

    domain = result.domains["D2"]                         # one result per domain, "D1" to "D5"
    print(domain.suggested_judgment.value)                # domain judgment

    answer = domain.signaling_results["2.1"]              # one result per question
    print(answer.response.value, answer.rationale)
    for span in answer.evidence:
        print(span.document_id, span.quoted_text)

    print(result.model_dump_json(indent=2))               # the complete assessment as JSON

.. note::

    The judgments are **suggestions**. A reviewer can record a different judgment for a domain or for the
    overall result in ``final_judgment``, together with an ``override_rationale``.


Example
-------

`examples/rob2_assessment.py <https://github.com/sciknoworg/YESciEval/blob/main/examples/rob2_assessment.py>`_
assesses one fictional trial result. Run it from the root of the repository:

.. code-block:: bash

    # Fixed example answers, no API key needed
    python -m examples.rob2_assessment

    # A real OpenAI model; the API key is read from the environment variable OPENAI_API_KEY
    python -m examples.rob2_assessment --model gpt-4o-mini


Source modules
--------------

- `yescieval/rubric/pointwise/rob2/runner.py <https://github.com/sciknoworg/YESciEval/blob/main/yescieval/rubric/pointwise/rob2/runner.py>`_:
  effect of interest, overall judgment and the runners.
