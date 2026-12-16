Overview
========

**RoB 2** (Risk of Bias 2) is the Cochrane tool for assessing the risk of bias in a result of a
randomized trial. Systematic reviews use it to judge how far the result of each included trial can
be trusted. YESciEval implements the version of 22 August 2019 for individually randomized,
parallel-group trials (see the
`official guidance <https://drive.google.com/file/d/19R9savfPdCHC8XLz2iiMvL_71lPJERWK/view>`_ and the
`RoB 2 website <https://www.riskofbias.info/welcome/rob-2-0-tool/current-version-of-rob-2>`_).
The tool is described in: Sterne JAC, Savović J, Page MJ, et al. RoB 2: a revised tool for assessing risk
of bias in randomised trials. `BMJ 2019;366:l4898 <https://doi.org/10.1136/bmj.l4898>`_.

An assessment is made for **one result** of a trial: one outcome and one comparison of an
intervention with a comparator. A trial with several outcomes needs one assessment per result.


Domains
-------

RoB 2 looks at five domains through which bias can enter a result:

.. list-table::
   :header-rows: 1
   :widths: 10 90

   * - Domain
     - Bias
   * - D1
     - Bias arising from the randomization process
   * - D2
     - Bias due to deviations from intended interventions
   * - D3
     - Bias due to missing outcome data
   * - D4
     - Bias in measurement of the outcome
   * - D5
     - Bias in selection of the reported result


Signalling questions
--------------------

Each domain has a set of **signalling questions**, 22 in total. They ask for facts about the trial,
for example "Was the allocation sequence random?". Each question is answered with Yes, Probably yes,
Probably no, No or No information. Some questions are asked only after certain answers to earlier
questions.


Judgments
---------

The answers of a domain lead to a judgment for that domain: **low** risk of bias, **some concerns**
or **high** risk of bias. RoB 2 gives an algorithm for each domain that maps the answers to a
suggested judgment. The five domain judgments then lead to an **overall** judgment for the result.


RoB 2 in YESciEval
------------------

- Each signalling question is a rubric that a judge answers from the documents of the trial:
  `Rubrics <rubrics.html>`_.
- The algorithms are fixed decision rules that compute the domain judgments and the overall
  judgment from the answers: `Assessment <assessment.html>`_.
