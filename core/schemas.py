from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Text = Annotated[str, Field(min_length=1)]
Importance = Literal["Must Have", "Preferred", "Responsibilities", "Nice to Have"]
Status = Literal["Matched", "Partially Matched", "Not Evidenced"]
Category = Literal[
    "Programming Languages",
    "Frontend",
    "Backend",
    "Databases",
    "Cloud",
    "DevOps",
    "AI/ML",
    "Tools",
    "Soft Skills",
    "Domain Knowledge",
    "Experience",
    "Education",
    "Certifications",
    "Other",
]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Block(Model):
    text: Text
    section: Text
    page: int | None


class Document(Model):
    name: Text
    kind: Literal["Resume", "Job description"]
    blocks: list[Block] = Field(min_length=1)
    layout_flags: list[str] = []


class Chunk(Model):
    chunk_id: Text
    document_type: Text
    source_filename: Text
    page_number: int | None
    section_name: Text
    original_text: Text

    @property
    def source(self):
        page = f" · p. {self.page_number}" if self.page_number else ""
        return f"{self.document_type} · {self.section_name}{page}"


class Citation(Model):
    chunk_id: Text
    quote: Text


class Fact(Citation):
    kind: Literal[
        "Name",
        "Contact",
        "Summary",
        "Skill",
        "Language",
        "Framework",
        "Tool",
        "Experience",
        "Internship",
        "Project",
        "Education",
        "Certification",
        "Achievement",
        "Responsibility",
        "Accomplishment",
    ]


class ResumeProfile(Model):
    facts: list[Fact]

    def items(self, *kinds):
        return [f.quote for f in self.facts if f.kind in kinds]


class Requirement(Model):
    skill: Text
    category: Category
    importance: Importance
    source: Citation


class AdditionalRequirements(Model):
    requirements: list[Requirement]


class JobProfile(Model):
    title: str
    company: str
    level: str
    minimum_experience: str
    education: list[str]
    languages: list[str]
    technologies: list[str]
    tools: list[str]
    soft_skills: list[str]
    domain: list[str]
    certifications: list[str]
    keywords: list[str]
    deliverables: list[str]
    requirements: list[Requirement] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self):
        if len({r.skill.casefold() for r in self.requirements}) != len(self.requirements):
            raise ValueError("Duplicate requirement")
        return self


class Practice(Model):
    learn: Text
    project: Text
    sequence: Text
    milestone: Text


class Judgment(Model):
    index: int = Field(ge=0)
    status: Status
    evidence: list[Citation]
    explanation: Text
    quality: Literal["Direct", "Transferable", "Limited", "None"]
    confidence: Literal["High", "Medium", "Low"]
    next_action: Text
    practice: Practice | None

    @model_validator(mode="after")
    def supported(self):
        missing = self.status == "Not Evidenced"
        if missing != (not self.evidence) or missing != (self.quality == "None"):
            raise ValueError("Inconsistent evidence")
        if self.status != "Matched" and not self.practice:
            raise ValueError("Gap needs a plan")
        return self


class Judgments(Model):
    results: list[Judgment]


class Rewrite(Model):
    focus: Text
    original: Citation
    suggestion: Text
    reason: Text


class Guidance(Model):
    strengths: list[str]
    improvements: list[str]
    rewrites: list[Rewrite]
    seven_days: list[Text] = Field(min_length=1)
    thirty_days: list[Text] = Field(min_length=1)
    interview: list[Text] = Field(min_length=1)


class QuestionContent(Model):
    question: Text
    difficulty: Literal["Easy", "Intermediate", "Advanced"]
    skill: Text
    reason: Text
    components: list[Text] = Field(min_length=1)
    framework: Text
    sources: list[Text] = Field(min_length=1)


class Question(QuestionContent):
    category: Literal[
        "Technical",
        "Conceptual",
        "Project-based",
        "Scenario-based",
        "Behavioral",
        "HR",
        "Experience-based",
    ]


class Interview(Model):
    questions: list[Question] = Field(min_length=12, max_length=15)


class InterviewDraft(Model):
    """Require every category in the same generation call, even on smaller models."""

    technical: list[QuestionContent] = Field(min_length=3, max_length=3)
    conceptual: list[QuestionContent] = Field(min_length=2, max_length=2)
    project_based: QuestionContent
    scenario_based: list[QuestionContent] = Field(min_length=2, max_length=2)
    behavioral: list[QuestionContent] = Field(min_length=2, max_length=2)
    hr: QuestionContent
    experience_based: QuestionContent

    def interview(self):
        items = []
        for key, group in self:
            category = "HR" if key == "hr" else key.replace("_", "-").capitalize()
            for content in group if isinstance(group, list) else [group]:
                question = Question(category=category, **content.model_dump())
                if key == "behavioral" and "STAR" not in question.framework.upper():
                    question.framework = (
                        "STAR · Situation, Task, Action, Result. " + question.framework
                    )
                items.append(question)
        return Interview(questions=items)


class Feedback(Model):
    correctness: Text
    clarity: Text
    completeness: Text
    relevance: Text
    structure: Text
    missing_concepts: Text
    outline: Text


class Answer(Model):
    answer: Text
    evidence: list[Citation]
