RoB 2 Risk-of-Bias Assessment
==============================

YESciEval can assess the risk of bias in a result of a randomized trial with **RoB 2**
(Risk of Bias 2, version of 22 August 2019 for individually randomized, parallel-group trials; see the
`official guidance <https://drive.google.com/file/d/19R9savfPdCHC8XLz2iiMvL_71lPJERWK/view>`_ and the
`RoB 2 website <https://www.riskofbias.info/welcome/rob-2-0-tool/current-version-of-rob-2>`_).
The tool is described in: Sterne JAC, Savović J, Page MJ, et al. RoB 2: a revised tool for assessing risk
of bias in randomised trials. `BMJ 2019;366:l4898 <https://doi.org/10.1136/bmj.l4898>`_.

An assessment has two parts:

1. A judge answers the **signalling questions** of RoB 2 from the documents of the trial.
   Each signalling question is one rubric.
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


Input
-----

``RoB2EvaluationInput`` describes the trial result:

.. list-table::
   :header-rows: 1
   :widths: 25 15 60

   * - Field
     - Required
     - Description
   * - ``study_id``
     - yes
     - Name or identifier of the trial.
   * - ``target_outcome``
     - yes
     - The outcome whose result is assessed.
   * - ``intervention``
     - yes
     - The experimental intervention.
   * - ``comparator``
     - yes
     - The comparator intervention.
   * - ``timepoint``
     - no
     - Time point of the outcome measurement.
   * - ``effect_of_interest``
     - for Domain 2
     - Set to ``"assignment"``. See `Conditional questions and effect of interest`_.
   * - ``evidence_documents``
     - yes
     - One or more ``EvidenceDocument`` objects with unique ``document_id`` values.

An ``EvidenceDocument`` has a ``document_id``, the ``content`` (the text the judge reads) and a
``document_type``: ``primary_report``, ``supplement``, ``protocol``, ``registry``, ``sap``
(statistical analysis plan) or ``other``.


Signalling questions
--------------------

RoB 2 has 22 signalling questions in five domains. Each domain is a package under
``yescieval.rubric.pointwise.rob2`` with its question rubrics, its workflow (``D1Workflow`` to
``D5Workflow``) and its decision rule (``D1DecisionRule`` to ``D5DecisionRule``), for example
``from yescieval.rubric.pointwise.rob2.randomization import RandomSequence, D1Workflow, D1DecisionRule``.

.. list-table::
   :header-rows: 1
   :widths: 6 24 50 20

   * - ID
     - Rubric
     - Signalling question
     - Asked
   * - **D1**
     - ``randomization``
     - **Randomization process**
     -
   * - 1.1
     - ``RandomSequence``
     - Was the allocation sequence random?
     - always
   * - 1.2
     - ``AllocationConcealment``
     - Was the allocation sequence concealed until participants were enrolled and assigned to interventions?
     - always
   * - 1.3
     - ``BaselineDifferences``
     - Did baseline differences between intervention groups suggest a problem with the randomization process?
     - always
   * - **D2**
     - ``intervention_deviations``
     - **Deviations from intended interventions**
     -
   * - 2.1
     - ``ParticipantAwareness``
     - Were participants aware of their assigned intervention during the trial?
     - always
   * - 2.2
     - ``CareProviderAwareness``
     - Were carers and people delivering the interventions aware of participants' assigned intervention during the trial?
     - always
   * - 2.3
     - ``TrialContextDeviations``
     - Were there deviations from the intended intervention that arose because of the trial context?
     - if Y/PY/NI to 2.1 or 2.2
   * - 2.4
     - ``DeviationOutcomeImpact``
     - Were these deviations likely to have affected the outcome?
     - if Y/PY to 2.3
   * - 2.5
     - ``DeviationBalance``
     - Were these deviations from intended intervention balanced between groups?
     - if Y/PY/NI to 2.4
   * - 2.6
     - ``AppropriateAnalysis``
     - Was an appropriate analysis used to estimate the effect of assignment to intervention?
     - always
   * - 2.7
     - ``AnalysisFailureImpact``
     - Was there potential for a substantial impact (on the result) of the failure to analyse participants in the group to which they were randomized?
     - if N/PN/NI to 2.6
   * - **D3**
     - ``missing_outcome_data``
     - **Missing outcome data**
     -
   * - 3.1
     - ``OutcomeDataAvailability``
     - Were data for this outcome available for all, or nearly all, participants randomized?
     - always
   * - 3.2
     - ``EvidenceNoMissingDataBias``
     - Is there evidence that the result was not biased by missing outcome data?
     - if N/PN/NI to 3.1
   * - 3.3
     - ``MissingnessCouldDepend``
     - Could missingness in the outcome depend on its true value?
     - if N/PN to 3.2
   * - 3.4
     - ``MissingnessLikelyDepended``
     - Is it likely that missingness in the outcome depended on its true value?
     - if Y/PY/NI to 3.3
   * - **D4**
     - ``outcome_measurement``
     - **Measurement of the outcome**
     -
   * - 4.1
     - ``MeasurementMethod``
     - Was the method of measuring the outcome inappropriate?
     - always
   * - 4.2
     - ``MeasurementDifference``
     - Could measurement or ascertainment of the outcome have differed between intervention groups?
     - always
   * - 4.3
     - ``AssessorAwareness``
     - Were outcome assessors aware of the intervention received by study participants?
     - if N/PN/NI to 4.1 and 4.2
   * - 4.4
     - ``AssessmentCouldBeInfluenced``
     - Could assessment of the outcome have been influenced by knowledge of intervention received?
     - if Y/PY/NI to 4.3
   * - 4.5
     - ``AssessmentLikelyInfluenced``
     - Is it likely that assessment of the outcome was influenced by knowledge of intervention received?
     - if Y/PY/NI to 4.4
   * - **D5**
     - ``reported_result_selection``
     - **Selection of the reported result**
     -
   * - 5.1
     - ``PrespecifiedAnalysis``
     - Were the data that produced this result analysed in accordance with a pre-specified analysis plan that was finalized before unblinded outcome data were available for analysis?
     - always
   * - 5.2
     - ``MultipleOutcomeMeasurements``
     - Is the numerical result being assessed likely to have been selected, on the basis of the results, from multiple eligible outcome measurements (e.g. scales, definitions, time points) within the outcome domain?
     - always
   * - 5.3
     - ``MultipleEligibleAnalyses``
     - Is the numerical result being assessed likely to have been selected, on the basis of the results, from multiple eligible analyses of the data?
     - always

The judge answers each question with one of these labels, a rationale and evidence quotes from the documents:

.. list-table::
   :header-rows: 1
   :widths: 15 25 60

   * - Label
     - Meaning
     - Use
   * - ``Y``
     - Yes
     - Firm evidence in the documents supports a Yes answer.
   * - ``PY``
     - Probably yes
     - No firm evidence, but the documents support a reasonable judgment of Yes.
   * - ``PN``
     - Probably no
     - No firm evidence, but the documents support a reasonable judgment of No.
   * - ``N``
     - No
     - Firm evidence in the documents supports a No answer.
   * - ``NI``
     - No information
     - The documents report too little to answer Probably yes or Probably no.
   * - ``NA``
     - Not applicable
     - Recorded for a question that is not asked.


Conditional questions and effect of interest
--------------------------------------------

Some questions are asked only after certain answers to earlier questions of the same domain (column
*Asked* above). A question that is not asked gets the response ``NA``, so a complete assessment has a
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

- `yescieval/base/rob2.py <https://github.com/sciknoworg/YESciEval/blob/main/yescieval/base/rob2.py>`_:
  input and result models and the parent classes.
- `yescieval/rubric/pointwise/rob2/ <https://github.com/sciknoworg/YESciEval/tree/main/yescieval/rubric/pointwise/rob2>`_:
  the five domain packages with their questions, workflows and decision rules.
- `yescieval/rubric/pointwise/rob2/runner.py <https://github.com/sciknoworg/YESciEval/blob/main/yescieval/rubric/pointwise/rob2/runner.py>`_:
  effect of interest, overall judgment and the runners.
