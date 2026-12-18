"""Database CRUD helpers for syllabi, analyses, topics, questions, plans, and chat."""

from typing import List, Optional, Sequence

from sqlalchemy.orm import Session, joinedload

from app.ai.schemas import QuestionItem, SummaryOutput, SyllabusAnalysisOutput
from app.db.models import (
    Chapter,
    ChatMessage,
    GeneratedQuestion,
    StudyPlan,
    Syllabus,
    SyllabusAnalysis,
    Topic,
)


def create_syllabus(
    db: Session,
    *,
    workspace_id: str,
    filename: str,
    file_type: str,
    file_size_bytes: int,
    detected_language: str,
    extraction_method: str,
    page_count: int,
    raw_text: str,
) -> Syllabus:
    """Persist an extracted syllabus document."""
    syllabus = Syllabus(
        workspace_id=workspace_id or "default",
        filename=filename,
        file_type=file_type,
        file_size_bytes=file_size_bytes,
        detected_language=detected_language,
        extraction_method=extraction_method,
        page_count=page_count,
        raw_text=raw_text,
    )
    db.add(syllabus)
    db.commit()
    db.refresh(syllabus)
    return syllabus


def list_syllabi(db: Session, workspace_id: str | None = None) -> List[Syllabus]:
    """Return all syllabi (optionally filtered by workspace) newest first."""
    query = db.query(Syllabus).options(
        joinedload(Syllabus.analysis),
        joinedload(Syllabus.topics),
    )
    if workspace_id:
        query = query.filter(Syllabus.workspace_id == workspace_id)
    return query.order_by(Syllabus.created_at.desc()).all()


def get_syllabus(db: Session, syllabus_id: int) -> Optional[Syllabus]:
    """Fetch a syllabus with all related analysis, chapters, topics, questions, plans, and chat."""
    return (
        db.query(Syllabus)
        .options(
            joinedload(Syllabus.analysis),
            joinedload(Syllabus.chapters).joinedload(Chapter.topics),
            joinedload(Syllabus.topics),
            joinedload(Syllabus.questions),
            joinedload(Syllabus.study_plans),
            joinedload(Syllabus.chat_messages),
        )
        .filter(Syllabus.id == syllabus_id)
        .first()
    )


def delete_syllabus(db: Session, syllabus_id: int) -> bool:
    """Delete a syllabus and cascade child rows."""
    syllabus = db.query(Syllabus).filter(Syllabus.id == syllabus_id).first()
    if not syllabus:
        return False
    db.delete(syllabus)
    db.commit()
    return True


def save_syllabus_analysis(
    db: Session,
    syllabus: Syllabus,
    analysis_out: SyllabusAnalysisOutput,
    model_used: str,
) -> Syllabus:
    """Replace existing structured analysis, chapters, and topics for a syllabus."""
    if syllabus.analysis:
        db.delete(syllabus.analysis)
    for ch in list(syllabus.chapters):
        db.delete(ch)
    for t in list(syllabus.topics):
        db.delete(t)
    db.flush()

    analysis = SyllabusAnalysis(
        syllabus_id=syllabus.id,
        course_title=analysis_out.course_title,
        course_code=analysis_out.course_code,
        description=analysis_out.description,
        objectives_json=analysis_out.objectives,
        outcomes_json=analysis_out.outcomes,
        references_json=analysis_out.references,
        ai_model_used=model_used,
    )
    db.add(analysis)

    topic_counter = 0
    for ch_idx, ch_data in enumerate(analysis_out.chapters):
        chapter = Chapter(
            syllabus_id=syllabus.id,
            order_index=ch_idx,
            title=ch_data.title,
            description=ch_data.description,
        )
        db.add(chapter)
        db.flush()

        for t_data in ch_data.topics:
            topic = Topic(
                chapter_id=chapter.id,
                syllabus_id=syllabus.id,
                order_index=topic_counter,
                title=t_data.title,
                subtopics_json=t_data.subtopics,
                importance_level=t_data.importance_level,
                importance_score=t_data.importance_score,
                importance_reason=t_data.importance_reason,
                difficulty=t_data.difficulty,
                prerequisites_json=t_data.prerequisites,
                related_topics_json=t_data.related_topics,
                is_completed=False,
            )
            db.add(topic)
            topic_counter += 1

    db.commit()
    return get_syllabus(db, syllabus.id)  # type: ignore[return-value]


def save_summaries(
    db: Session,
    syllabus: Syllabus,
    summary_out: SummaryOutput,
    language: str,
) -> Syllabus:
    """Persist overall and topic-level summaries in English or Urdu."""
    if not syllabus.analysis:
        syllabus.analysis = SyllabusAnalysis(syllabus_id=syllabus.id)
        db.add(syllabus.analysis)

    if language == "ur":
        syllabus.analysis.overall_summary_ur = summary_out.overall_summary
    else:
        syllabus.analysis.overall_summary_en = summary_out.overall_summary

    by_title = {t.title.strip().lower(): t for t in syllabus.topics}
    for item in summary_out.topic_summaries:
        key = item.topic_title.strip().lower()
        topic = by_title.get(key)
        if not topic:
            # Partial match fallback
            for t_key, candidate in by_title.items():
                if key in t_key or t_key in key:
                    topic = candidate
                    break
        if topic:
            if language == "ur":
                topic.summary_ur = item.summary
                topic.simple_explanation_ur = item.simple_explanation
            else:
                topic.summary_en = item.summary
                topic.simple_explanation_en = item.simple_explanation

    db.commit()
    return get_syllabus(db, syllabus.id)  # type: ignore[return-value]


def toggle_topic_completion(
    db: Session, topic_id: int, is_completed: Optional[bool] = None
) -> Optional[Topic]:
    """Toggle or set a topic's completion status."""
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        return None
    topic.is_completed = (not topic.is_completed) if is_completed is None else is_completed
    db.commit()
    db.refresh(topic)
    return topic


def save_generated_questions(
    db: Session,
    syllabus_id: int,
    topic_id: Optional[int],
    language: str,
    items: Sequence[QuestionItem],
) -> List[GeneratedQuestion]:
    """Store newly generated practice questions."""
    saved: List[GeneratedQuestion] = []
    for q in items:
        row = GeneratedQuestion(
            syllabus_id=syllabus_id,
            topic_id=topic_id,
            question_type=q.question_type,
            difficulty=q.difficulty,
            language=language,
            question_text=q.question_text,
            options_json=q.options,
            correct_answer=q.correct_answer,
            explanation=q.explanation,
        )
        db.add(row)
        saved.append(row)
    db.commit()
    for row in saved:
        db.refresh(row)
    return saved


def save_study_plan(
    db: Session,
    syllabus_id: int,
    exam_date: str,
    daily_hours: float,
    schedule_json: dict,
) -> StudyPlan:
    """Persist a generated study plan."""
    plan = StudyPlan(
        syllabus_id=syllabus_id,
        exam_date=exam_date,
        daily_hours=daily_hours,
        schedule_json=schedule_json,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


def append_chat_message(
    db: Session,
    syllabus_id: int,
    role: str,
    language: str,
    content: str,
) -> ChatMessage:
    """Save a chat message in conversation history."""
    msg = ChatMessage(
        syllabus_id=syllabus_id,
        role=role,
        language=language,
        content=content,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg
