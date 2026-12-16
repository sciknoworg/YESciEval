## Changelog

### v0.11.0 (December 16, 2026)
* Added RoB 2 (Risk of Bias 2) assessment for randomized trials: the 22 signalling-question rubrics across the five domains, per-domain workflows and decision rules, the overall judgment rule, and `RoB2AssessmentRunner` (Issue [#49] [#50]) (PR [#69] [#70] [#71] [#73])
* Added rubric response models (`RubricLikertScale`, `RubricPairwiseLikertScale`) and `validate_result()` used by `GPTCustomAutoJudge` and `GPTParser` (Issue [#50] [#55] [#56])
* Added `max_attempts` and `retry_delay` retry options to `GPTCustomAutoJudge` and `GPTParser`
* Added `SynthesisRubric` base class and moved synthesis inputs out of the base `Rubric` (Issue [#54]) (PR [#66])
* Added gap pairwise rubric `GapIdentification` and relevant injectors (Issue [#30]) (PR [#43] [#44])
* Added innovation pairwise rubric `StateOfTheArtAndNovelty` and relevant injectors (Issue [#29]) (PR [#45] [#46])
* Added RoB 2 documentation (overview, rubrics and assessment pages) and the `examples/rob2_assessment.py` example
* Added unittests for RoB 2, judges, parsers, utils and response models
* Run CI tests on pull requests to `dev`
* Updated documentation and README
* Fixed typo in the README pairwise rigor import path

### v0.10.0 (April 22, 2026)
* Minor fix to documentation (PR [#41])
* Add unittests for injectors (PR [#41])
* Added rigor pairwise rubrics and relevant injectors (PR [#41] and [#42] Issue [#33])

### v0.9.0 (April 20, 2026)
* Documentation fix
* Fix to variable names for answer
* Added new parent class for rubric categories
* Added new rubric category (pairwise/breadth)
* Readme fixes
* Added unittests

### v0.8.0 (April 10, 2026)
- added pairwise evaluation support for the dimension - Depth (Issue [#28]) (PR [#36])
- Updated documentations for structure changes in the package.
- minor bug fixing and refactoring.
- refactor injectors and examplers.
- update readme.
- imporvement to rubric base prompt to support pointwise and pairwise rubrics.
- added `eval_type` variable to rubrics for supporting pointwise and pairwise evaluation.

### v0.7.0 (March 4, 2026)
- Added prompts and integration for deep research dimension - Rigor  (Issue [#17] [#16]) (PR [#24])
- Refactor rubrics structure by evaluation category (Pointwise / Pairwise) (Issue [#25] & [#7]) (PR [#27])
- Updated documentations

### v0.6.0 (February 9, 2026)
- Added prompt and integration for the GapIdentification rubric  (Issue [#14]) (PR [#20])
- Added prompt and integration for the StateOfTheArtAndNovelty rubric (Issue [#15]) (PR [#21])
- Added rubrics for Breadth Dimension (Issue [#12]) (PR [#19])
- Updated documentations

### v0.5.0 (January 29, 2026)
- Added Example and Vocab Injectors for Deep Research Rubric (PR [#13])
- Updated documentations (PR [#13])
- Minor refactoring ([#11])

### v0.4.0 (January 13, 2026)
- Add a GPT custom jude (PR [#5])
- Update documentation 
- Minor bug fixing in deep research rubrics and judges
- Update Readme

### v0.3.0 (December 20, 2025)
- Add more rubrics (PR [#3])
- Update documentation for new rubrics
- Minor bug fixing
- Update Readme

### v0.2.0 (May 30, 2025)
- Add custom judge module.
- Add documentation.
- Bug fixing.
- Add readme.
- Add test CI/CD

### v0.1.0 (May 30, 2025)
- First version of YESciEval