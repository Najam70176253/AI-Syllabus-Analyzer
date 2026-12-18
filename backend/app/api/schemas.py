"""Request and response schemas for REST API endpoints."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    output_language: Literal["en", "ur"] = "en"


class SummarizeRequest(BaseModel):
    language: Literal["en", "ur"] = "en"


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1)
    target_language: Literal["en", "ur"]


class TopicToggleRequest(BaseModel):
    is_completed: Optional[bool] = None


class QuestionGenerateRequest(BaseModel):
    topic_id: Optional[int] = None
    question_type: Literal["mcq", "short", "long", "conceptual"] = "mcq"
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Intermediate"
    language: Literal["en", "ur"] = "en"
    count: int = Field(default=5, ge=1, le=15)


class StudyPlanRequest(BaseModel):
    exam_date: str
    daily_hours: float = Field(..., gt=0, le=16)
    completed_topic_ids: List[int] = Field(default_factory=list)
    language: Literal["en", "ur"] = "en"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    language: Literal["en", "ur"] = "en"


class CompareRequest(BaseModel):
    syllabus_ids: List[int] = Field(..., min_length=2, max_length=5)
    language: Literal["en", "ur"] = "en"
