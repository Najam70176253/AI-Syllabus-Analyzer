"""Pydantic schemas for structured AI outputs."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class TopicSchema(BaseModel):
    """Structured syllabus topic with importance, difficulty, and prerequisites."""

    title: str = Field(..., description="Topic title grounded in the syllabus")
    subtopics: List[str] = Field(default_factory=list, description="Subtopics listed under this topic")
    importance_level: Literal["major", "minor"] = Field(
        default="major", description="Major or minor importance in the syllabus"
    )
    importance_score: float = Field(
        default=0.6, ge=0.0, le=1.0, description="Prominence score between 0.0 and 1.0"
    )

    @field_validator("importance_score", mode="before")
    @classmethod
    def _clamp_importance_score(cls, v: float) -> float:
        try:
            return round(min(max(float(v), 0.0), 1.0), 2)
        except (TypeError, ValueError):
            return 0.5
    importance_reason: str = Field(
        ...,
        description="Why this topic is important based strictly on syllabus depth, prominence, and prerequisite role (never predict exam questions)",
    )
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = Field(
        default="Intermediate"
    )
    prerequisites: List[str] = Field(
        default_factory=list, description="Earlier topics helpful before studying this topic"
    )
    related_topics: List[str] = Field(
        default_factory=list, description="Related topics in the course"
    )


class ChapterSchema(BaseModel):
    """Course chapter or unit containing topics."""

    title: str
    description: Optional[str] = None
    topics: List[TopicSchema] = Field(default_factory=list)


class SyllabusAnalysisOutput(BaseModel):
    """Complete structured extraction of a course syllabus."""

    course_title: Optional[str] = None
    course_code: Optional[str] = None
    description: Optional[str] = None
    objectives: List[str] = Field(default_factory=list)
    outcomes: List[str] = Field(default_factory=list)
    references: List[str] = Field(default_factory=list)
    chapters: List[ChapterSchema] = Field(default_factory=list)


class TopicSummaryItem(BaseModel):
    """Summary and simple explanation for a single topic."""

    topic_title: str
    summary: str
    simple_explanation: str


class SummaryOutput(BaseModel):
    """Course-wide and topic-level bilingual summary output."""

    overall_summary: str
    topic_summaries: List[TopicSummaryItem] = Field(default_factory=list)


class QuestionItem(BaseModel):
    """Single practice question grounded in syllabus content."""

    question_type: Literal["mcq", "short", "long", "conceptual"]
    difficulty: Literal["Beginner", "Intermediate", "Advanced"]
    question_text: str
    options: List[str] = Field(
        default_factory=list,
        description="Exactly 4 choices for MCQ questions; empty list for non-MCQ",
    )
    correct_answer: str
    explanation: str


class QuestionSetOutput(BaseModel):
    """Batch of generated practice questions."""

    questions: List[QuestionItem] = Field(default_factory=list)


class TranslationOutput(BaseModel):
    """Translated syllabus or summary text."""

    translated_text: str


class ChatbotOutput(BaseModel):
    """Grounded study chatbot response."""

    answer: str
    grounded_in_syllabus: bool = True
    referenced_topics: List[str] = Field(default_factory=list)


class SharedTopicItem(BaseModel):
    """A topic shared across two or more compared syllabi."""

    topic_name: str
    courses_present: List[str]
    similarity_note: str


class UniqueCourseTopics(BaseModel):
    """Topics unique to one course in a comparison."""

    course_label: str
    unique_topics: List[str] = Field(default_factory=list)


class SyllabusComparisonOutput(BaseModel):
    """Cross-syllabus overlap and difference comparison."""

    shared_topics: List[SharedTopicItem] = Field(default_factory=list)
    unique_topics_by_course: List[UniqueCourseTopics] = Field(default_factory=list)
    summary: str
