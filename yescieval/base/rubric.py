from abc import ABC
from pydantic import BaseModel
from typing import ClassVar, Dict, List, Optional, Type
from ..injector import ExampleInjector, VocabularyInjector
from .parser import RubricLikertScale, RubricPairwiseLikertScale

class Rubric(BaseModel, ABC):
    """
    Abstract base class for evaluation rubrics.

    Holds only behavior shared by all evaluation tasks; task-specific inputs
    are declared by subclasses. Subclasses must implement `verbalize_user_prompt`.

    `response_model` declares the Pydantic model of one evaluation result;
    subclasses with a different result format override it at class level.
    """
    response_model: ClassVar[Type[BaseModel]] = RubricLikertScale

    system_prompt_template: str
    name: str = "Rubric"
    user_prompt_template: str

    domain: Optional[str] = None
    vocabulary: Optional[VocabularyInjector] = None
    example: Optional[ExampleInjector] = None

    model_config = {"arbitrary_types_allowed": True} # Not used in the class but unable to generate
                                                     # pydantic-core schema for vocab and example injectors

    def verbalize_user_prompt(self):
        raise NotImplementedError

    def validate_result(self, result: BaseModel) -> BaseModel:
        """
        Apply rubric-specific checks to a result already validated against `response_model`.

        The default accepts every result unchanged. Subclasses override this to reject
        results that are valid for the schema but not for the rubric, by raising `ValueError`.
        """
        return result

    def verbalize_system_prompt(self):
        system_prompt_template = self.system_prompt_template
        if self.domain:
            if self.vocabulary:
                system_prompt_template = self.vocabulary.format_prompt(prompt=system_prompt_template, domain=self.domain)
            if self.example:
                system_prompt_template = self.example.format_prompt(prompt=system_prompt_template,
                                                                      domain=self.domain,
                                                                      rubric_id=self.name,
                                                                      eval_type=self.eval_type)
        return system_prompt_template

    def instruct(self) -> List[Dict[str, str]]:
        message = [
            {"role": "system", "content":  self.verbalize_system_prompt()},
            {"role": "user", "content": self.verbalize_user_prompt()},
        ]
        return message


class SynthesisRubric(Rubric):
    """
    Base class for scientific-synthesis rubrics.
    Declares the research question and source papers shared by pointwise and pairwise rubrics.
    """
    papers: Dict[str, str]
    question: str

    def render_papers(self) -> str:
        paper_content = ""
        for idx, (title, abstract) in enumerate(self.papers.items()):
            paper_content += f"{idx + 1}. {title}\n\n{abstract}\n\n"
        return paper_content


class PointwiseRubric(SynthesisRubric):
    """
    Base class for pointwise (single-answer) evaluation rubrics.
    Evaluates a single answer against a research question and set of papers.
    """
    eval_type: str = "pointwise"
    answer: str
    user_prompt_template: str = ("Evaluate and rate the quality of the following scientific synthesis "
                                 "according to the characteristics given in the system prompt.\n"
                                 "\n<scientific-synthesis>\n{answer}\n</scientific-synthesis>\n"
                                 "\n<research-question>\n{question}\n</research-question>\n"
                                 "\n<paper-titles-and-abstracts>\n{content}\n</paper-titles-and-abstracts>\n\n###")

    def verbalize_user_prompt(self) -> str:
        return self.user_prompt_template.format(
            question=self.question,
            answer=self.answer,
            content=self.render_papers(),
        )
 
 
class PairwiseRubric(SynthesisRubric):
    """
    Base class for pairwise (two-answer comparison) evaluation rubrics.
    Evaluates two answers (A and B) against a research question and set of papers.
    """
    response_model: ClassVar[Type[BaseModel]] = RubricPairwiseLikertScale

    eval_type: str = "pairwise"
    answer_a: str
    answer_b: str
    user_prompt_template: str = ("Evaluate and rate the quality of the following scientific synthesis "
                                 "according to the characteristics given in the system prompt.\n"
                                 "\n<scientific-synthesis-A>\n{answer_a}\n</scientific-synthesis-A>\n"
                                 "\n<scientific-synthesis-B>\n{answer_b}\n</scientific-synthesis-B>\n"
                                 "\n<research-question>\n{question}\n</research-question>\n"
                                 "\n<paper-titles-and-abstracts>\n{content}\n</paper-titles-and-abstracts>\n\n###")
 
    def verbalize_user_prompt(self) -> str:
        return self.user_prompt_template.format(
            question=self.question,
            answer_a=self.answer_a,
            answer_b=self.answer_b,
            content=self.render_papers(),
        )
 