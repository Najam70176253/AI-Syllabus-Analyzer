"""SQLAlchemy ORM models for AI Syllabus Analyzer."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Syllabus(Base):
    """Uploaded syllabus metadata and extracted document text."""

    __tablename__ = "syllabi"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    workspace_id: Mapped[str] = mapped_column(String(64), default="default", index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    detected_language: Mapped[str] = mapped_column(String(32), default="en")
    extraction_method: Mapped[str] = mapped_column(String(32), default="native")
    page_count: Mapped[int] = mapped_column(Integer, default=1)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    analysis: Mapped[Optional["SyllabusAnalysis"]] = relationship(
        back_populates="syllabus",
        uselist=False,
        cascade="all, delete-orphan",
    )
    chapters: Mapped[List["Chapter"]] = relationship(
        back_populates="syllabus",
        order_by="Chapter.order_index",
        cascade="all, delete-orphan",
    )
    topics: Mapped[List["Topic"]] = relationship(
        back_populates="syllabus",
        order_by="Topic.order_index",
        cascade="all, delete-orphan",
    )
    questions: Mapped[List["GeneratedQuestion"]] = relationship(
        back_populates="syllabus",
        cascade="all, delete-orphan",
    )
    study_plans: Mapped[List["StudyPlan"]] = relationship(
        back_populates="syllabus",
        cascade="all, delete-orphan",
    )
    chat_messages: Mapped[List["ChatMessage"]] = relationship(
        back_populates="syllabus",
        order_by="ChatMessage.created_at",
        cascade="all, delete-orphan",
    )


class SyllabusAnalysis(Base):
    """Structured AI analysis for a syllabus."""

    __tablename__ = "syllabus_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    syllabus_id: Mapped[int] = mapped_column(
        ForeignKey("syllabi.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    course_title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    course_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    objectives_json: Mapped[list] = mapped_column(JSON, default=list)
    outcomes_json: Mapped[list] = mapped_column(JSON, default=list)
    references_json: Mapped[list] = mapped_column(JSON, default=list)
    overall_summary_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    overall_summary_ur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_model_used: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    syllabus: Mapped["Syllabus"] = relationship(back_populates="analysis")


class Chapter(Base):
    """Course chapter or unit extracted from a syllabus."""

    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    syllabus_id: Mapped[int] = mapped_column(
        ForeignKey("syllabi.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    syllabus: Mapped["Syllabus"] = relationship(back_populates="chapters")
    topics: Mapped[List["Topic"]] = relationship(
        back_populates="chapter",
        order_by="Topic.order_index",
        cascade="all, delete-orphan",
    )


class Topic(Base):
    """Syllabus topic with importance, difficulty, prerequisites, and summaries."""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chapter_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("chapters.id", ondelete="CASCADE"), index=True, nullable=True
    )
    syllabus_id: Mapped[int] = mapped_column(
        ForeignKey("syllabi.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subtopics_json: Mapped[list] = mapped_column(JSON, default=list)
    importance_level: Mapped[str] = mapped_column(String(32), default="major")
    importance_score: Mapped[float] = mapped_column(Float, default=0.5)
    importance_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(32), default="Intermediate")
    prerequisites_json: Mapped[list] = mapped_column(JSON, default=list)
    related_topics_json: Mapped[list] = mapped_column(JSON, default=list)
    summary_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary_ur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    simple_explanation_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    simple_explanation_ur: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)

    chapter: Mapped[Optional["Chapter"]] = relationship(back_populates="topics")
    syllabus: Mapped["Syllabus"] = relationship(back_populates="topics")
    questions: Mapped[List["GeneratedQuestion"]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
    )


class GeneratedQuestion(Base):
    """AI-generated practice question anchored to a syllabus/topic."""

    __tablename__ = "generated_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    syllabus_id: Mapped[int] = mapped_column(
        ForeignKey("syllabi.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"), index=True, nullable=True
    )
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(32), default="Intermediate")
    language: Mapped[str] = mapped_column(String(16), default="en")
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[list] = mapped_column(JSON, default=list)
    correct_answer: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    syllabus: Mapped["Syllabus"] = relationship(back_populates="questions")
    topic: Mapped[Optional["Topic"]] = relationship(back_populates="questions")


class StudyPlan(Base):
    """Personalized study schedule for a syllabus."""

    __tablename__ = "study_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    syllabus_id: Mapped[int] = mapped_column(
        ForeignKey("syllabi.id", ondelete="CASCADE"), index=True, nullable=False
    )
    exam_date: Mapped[str] = mapped_column(String(32), nullable=False)
    daily_hours: Mapped[float] = mapped_column(Float, nullable=False)
    schedule_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    syllabus: Mapped["Syllabus"] = relationship(back_populates="study_plans")


class ChatMessage(Base):
    """Grounded study chatbot message history."""

    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    syllabus_id: Mapped[int] = mapped_column(
        ForeignKey("syllabi.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    syllabus: Mapped["Syllabus"] = relationship(back_populates="chat_messages")
