"""FastAPI REST endpoints for syllabus upload, analysis, AI tools, planner, and reports."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.ai.analyzer import analyze_syllabus_text
from app.ai.chatbot import answer_syllabus_question
from app.ai.client import OpenRouterClient
from app.ai.questions import generate_questions
from app.ai.summarizer import summarize_syllabus, translate_content
from app.api.schemas import (
    AnalyzeRequest,
    ChatRequest,
    CompareRequest,
    QuestionGenerateRequest,
    StudyPlanRequest,
    SummarizeRequest,
    TopicToggleRequest,
    TranslateRequest,
)
from app.comparison.comparator import ComparableSyllabus, compare_syllabi
from app.db import crud
from app.db.database import get_db
from app.db.models import Syllabus
from app.doc_processor.extractor import extract_document
from app.planner.scheduler import TopicPlanInput, generate_study_schedule
from app.reports.pdf_builder import build_report_pdf
from app.utils.errors import AppError

router = APIRouter(prefix="/api", tags=["Syllabus Analyzer"])


def _client_from_header(x_openrouter_api_key: Optional[str]) -> OpenRouterClient:
    """Create an OpenRouterClient using optional request override or server env key."""
    key = x_openrouter_api_key.strip() if x_openrouter_api_key and x_openrouter_api_key.strip() else None
    return OpenRouterClient(api_key=key)


def _serialize_topic(t) -> dict:
    return {
        "id": t.id,
        "chapter_id": t.chapter_id,
        "title": t.title,
        "subtopics": t.subtopics_json or [],
        "importance_level": t.importance_level,
        "importance_score": t.importance_score,
        "importance_reason": t.importance_reason,
        "difficulty": t.difficulty,
        "prerequisites": t.prerequisites_json or [],
        "related_topics": t.related_topics_json or [],
        "summary_en": t.summary_en,
        "summary_ur": t.summary_ur,
        "simple_explanation_en": t.simple_explanation_en,
        "simple_explanation_ur": t.simple_explanation_ur,
        "is_completed": t.is_completed,
    }


def _serialize_syllabus_detail(s: Syllabus, warnings: list[str] | None = None) -> dict:
    topics = list(s.topics or [])
    total_topics = len(topics)
    total_subtopics = sum(len(t.subtopics_json or []) for t in topics)
    completed_count = sum(1 for t in topics if t.is_completed)
    diff_counts = {"Beginner": 0, "Intermediate": 0, "Advanced": 0}
    imp_counts = {"major": 0, "minor": 0}
    for t in topics:
        if t.difficulty in diff_counts:
            diff_counts[t.difficulty] += 1
        if t.importance_level in imp_counts:
            imp_counts[t.importance_level] += 1

    latest_plan = s.study_plans[-1] if s.study_plans else None

    return {
        "id": s.id,
        "workspace_id": s.workspace_id,
        "filename": s.filename,
        "file_type": s.file_type,
        "file_size_bytes": s.file_size_bytes,
        "detected_language": s.detected_language,
        "extraction_method": s.extraction_method,
        "page_count": s.page_count,
        "raw_text": s.raw_text,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "warnings": warnings or [],
        "stats": {
            "total_chapters": len(s.chapters or []),
            "total_topics": total_topics,
            "total_subtopics": total_subtopics,
            "completed_topics": completed_count,
            "progress_percent": round((completed_count / total_topics) * 100, 1)
            if total_topics
            else 0.0,
            "difficulty_distribution": diff_counts,
            "importance_distribution": imp_counts,
        },
        "analysis": {
            "course_title": s.analysis.course_title,
            "course_code": s.analysis.course_code,
            "description": s.analysis.description,
            "objectives": s.analysis.objectives_json or [],
            "outcomes": s.analysis.outcomes_json or [],
            "references": s.analysis.references_json or [],
            "overall_summary_en": s.analysis.overall_summary_en,
            "overall_summary_ur": s.analysis.overall_summary_ur,
            "ai_model_used": s.analysis.ai_model_used,
        }
        if s.analysis
        else None,
        "chapters": [
            {
                "id": ch.id,
                "order_index": ch.order_index,
                "title": ch.title,
                "description": ch.description,
                "topics": [_serialize_topic(t) for t in ch.topics],
            }
            for ch in (s.chapters or [])
        ],
        "topics": [_serialize_topic(t) for t in topics],
        "questions": [
            {
                "id": q.id,
                "topic_id": q.topic_id,
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "language": q.language,
                "question_text": q.question_text,
                "options": q.options_json or [],
                "correct_answer": q.correct_answer,
                "explanation": q.explanation,
                "created_at": q.created_at.isoformat() if q.created_at else None,
            }
            for q in (s.questions or [])
        ],
        "study_plan": {
            "id": latest_plan.id,
            "exam_date": latest_plan.exam_date,
            "daily_hours": latest_plan.daily_hours,
            **(latest_plan.schedule_json or {}),
        }
        if latest_plan
        else None,
        "chat_messages": [
            {
                "id": m.id,
                "role": m.role,
                "language": m.language,
                "content": m.content,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in (s.chat_messages or [])
        ],
    }


def _get_or_404(db: Session, syllabus_id: int) -> Syllabus:
    syllabus = crud.get_syllabus(db, syllabus_id)
    if not syllabus:
        raise HTTPException(status_code=404, detail="Syllabus not found.")
    return syllabus


@router.get("/syllabi")
def list_syllabi_endpoint(
    workspace_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List uploaded syllabi with basic summary metrics."""
    rows = crud.list_syllabi(db, workspace_id=workspace_id)
    items = []
    for s in rows:
        topics = list(s.topics or [])
        total = len(topics)
        done = sum(1 for t in topics if t.is_completed)
        items.append(
            {
                "id": s.id,
                "workspace_id": s.workspace_id,
                "filename": s.filename,
                "file_type": s.file_type,
                "detected_language": s.detected_language,
                "extraction_method": s.extraction_method,
                "page_count": s.page_count,
                "course_title": s.analysis.course_title if s.analysis else None,
                "course_code": s.analysis.course_code if s.analysis else None,
                "has_analysis": s.analysis is not None,
                "total_topics": total,
                "completed_topics": done,
                "progress_percent": round((done / total) * 100, 1) if total else 0.0,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
        )
    return items


@router.post("/syllabi/upload")
async def upload_syllabus_endpoint(
    file: UploadFile = File(...),
    workspace_id: str = Form("default"),
    output_language: str = Form("en"),
    run_analysis: bool = Form(True),
    x_openrouter_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """Upload PDF/DOCX syllabus, extract text (with OCR if needed), and optionally analyze."""
    content = await file.read()
    extracted = extract_document(file.filename, content, openrouter_api_key=x_openrouter_api_key)

    syllabus = crud.create_syllabus(
        db,
        workspace_id=workspace_id,
        filename=extracted.filename,
        file_type=extracted.file_type,
        file_size_bytes=extracted.size_bytes,
        detected_language=extracted.detected_language,
        extraction_method=extracted.extraction_method,
        page_count=extracted.page_count,
        raw_text=extracted.raw_text,
    )

    warnings = list(extracted.warnings)
    if run_analysis:
        lang = "ur" if output_language == "ur" else "en"
        try:
            client = _client_from_header(x_openrouter_api_key)
            analysis_out, model_used = analyze_syllabus_text(
                raw_text=extracted.raw_text,
                detected_language=extracted.detected_language,
                output_language=lang,
                client=client,
            )
            syllabus = crud.save_syllabus_analysis(db, syllabus, analysis_out, model_used)
        except AppError as exc:
            warnings.append(f"Document extracted, but AI analysis did not run: {exc.message}")

    full = _get_or_404(db, syllabus.id)
    return _serialize_syllabus_detail(full, warnings=warnings)


@router.get("/syllabi/{syllabus_id}")
def get_syllabus_endpoint(syllabus_id: int, db: Session = Depends(get_db)) -> dict:
    """Retrieve full structured syllabus details."""
    syllabus = _get_or_404(db, syllabus_id)
    return _serialize_syllabus_detail(syllabus)


@router.delete("/syllabi/{syllabus_id}")
def delete_syllabus_endpoint(syllabus_id: int, db: Session = Depends(get_db)) -> dict:
    """Delete an uploaded syllabus."""
    deleted = crud.delete_syllabus(db, syllabus_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Syllabus not found.")
    return {"deleted": True, "id": syllabus_id}


@router.post("/syllabi/{syllabus_id}/analyze")
def analyze_syllabus_endpoint(
    syllabus_id: int,
    payload: AnalyzeRequest,
    x_openrouter_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """Run or re-run AI syllabus analysis in English or Urdu."""
    syllabus = _get_or_404(db, syllabus_id)
    client = _client_from_header(x_openrouter_api_key)
    analysis_out, model_used = analyze_syllabus_text(
        raw_text=syllabus.raw_text,
        detected_language=syllabus.detected_language,
        output_language=payload.output_language,
        client=client,
    )
    updated = crud.save_syllabus_analysis(db, syllabus, analysis_out, model_used)
    return _serialize_syllabus_detail(updated)


@router.post("/syllabi/{syllabus_id}/summarize")
def summarize_syllabus_endpoint(
    syllabus_id: int,
    payload: SummarizeRequest,
    x_openrouter_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """Generate overall and per-topic summaries + simple explanations in English or Urdu."""
    syllabus = _get_or_404(db, syllabus_id)
    topic_titles = [t.title for t in syllabus.topics]
    client = _client_from_header(x_openrouter_api_key)
    summary_out, _ = summarize_syllabus(
        raw_text=syllabus.raw_text,
        topic_titles=topic_titles,
        language=payload.language,
        client=client,
    )
    updated = crud.save_summaries(db, syllabus, summary_out, payload.language)
    return _serialize_syllabus_detail(updated)


@router.post("/translate")
def translate_endpoint(
    payload: TranslateRequest,
    x_openrouter_api_key: Optional[str] = Header(default=None),
) -> dict:
    """Translate syllabus text or summaries between English and Urdu."""
    client = _client_from_header(x_openrouter_api_key)
    translated, model_used = translate_content(
        text=payload.text,
        target_language=payload.target_language,
        client=client,
    )
    return {
        "target_language": payload.target_language,
        "translated_text": translated,
        "model_used": model_used,
    }


@router.patch("/topics/{topic_id}/toggle")
def toggle_topic_endpoint(
    topic_id: int,
    payload: TopicToggleRequest | None = None,
    db: Session = Depends(get_db),
) -> dict:
    """Mark a topic as completed or incomplete for progress tracking."""
    explicit = payload.is_completed if payload else None
    topic = crud.toggle_topic_completion(db, topic_id, explicit)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found.")
    return _serialize_topic(topic)


@router.post("/syllabi/{syllabus_id}/questions")
def generate_questions_endpoint(
    syllabus_id: int,
    payload: QuestionGenerateRequest,
    x_openrouter_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """Generate deduplicated practice questions for a topic or full syllabus."""
    syllabus = _get_or_404(db, syllabus_id)
    target_topic = None
    if payload.topic_id is not None:
        target_topic = next((t for t in syllabus.topics if t.id == payload.topic_id), None)
        if not target_topic:
            raise HTTPException(status_code=404, detail="Selected topic not found in this syllabus.")

    topic_title = (
        target_topic.title
        if target_topic
        else (syllabus.analysis.course_title if syllabus.analysis and syllabus.analysis.course_title else syllabus.filename)
    )
    subtopics = target_topic.subtopics_json if target_topic else [t.title for t in syllabus.topics[:15]]
    existing_texts = [q.question_text for q in syllabus.questions]

    client = _client_from_header(x_openrouter_api_key)
    items, model_used = generate_questions(
        raw_text=syllabus.raw_text,
        topic_title=topic_title,
        subtopics=subtopics,
        question_type=payload.question_type,
        difficulty=payload.difficulty,
        language=payload.language,
        count=payload.count,
        existing_questions=existing_texts,
        client=client,
    )
    saved = crud.save_generated_questions(
        db,
        syllabus_id=syllabus.id,
        topic_id=target_topic.id if target_topic else None,
        language=payload.language,
        items=items,
    )
    return {
        "model_used": model_used,
        "generated_count": len(saved),
        "questions": [
            {
                "id": q.id,
                "topic_id": q.topic_id,
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "language": q.language,
                "question_text": q.question_text,
                "options": q.options_json or [],
                "correct_answer": q.correct_answer,
                "explanation": q.explanation,
            }
            for q in saved
        ],
    }


@router.post("/syllabi/{syllabus_id}/study-plan")
def create_study_plan_endpoint(
    syllabus_id: int,
    payload: StudyPlanRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Generate and persist a personalized study plan up to the exam date."""
    syllabus = _get_or_404(db, syllabus_id)
    if not syllabus.topics:
        raise HTTPException(
            status_code=400,
            detail="Please run syllabus analysis first so topics can be scheduled.",
        )

    plan_inputs = [
        TopicPlanInput(
            id=t.id,
            title=t.title,
            difficulty=t.difficulty,
            importance_level=t.importance_level,
            importance_score=t.importance_score,
            prerequisites=t.prerequisites_json or [],
            is_completed=t.is_completed,
        )
        for t in syllabus.topics
    ]
    schedule = generate_study_schedule(
        topics=plan_inputs,
        exam_date_str=payload.exam_date,
        daily_hours=payload.daily_hours,
        completed_topic_ids=payload.completed_topic_ids,
        language=payload.language,
    )
    saved = crud.save_study_plan(
        db,
        syllabus_id=syllabus.id,
        exam_date=payload.exam_date,
        daily_hours=payload.daily_hours,
        schedule_json=schedule,
    )
    return {"id": saved.id, **schedule}


@router.post("/syllabi/{syllabus_id}/chat")
def chat_endpoint(
    syllabus_id: int,
    payload: ChatRequest,
    x_openrouter_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """Answer a student's question grounded strictly in the uploaded syllabus."""
    syllabus = _get_or_404(db, syllabus_id)
    history = [
        {"role": m.role, "content": m.content}
        for m in (syllabus.chat_messages or [])
    ]
    topic_titles = [t.title for t in syllabus.topics]
    course_title = syllabus.analysis.course_title if syllabus.analysis else syllabus.filename

    client = _client_from_header(x_openrouter_api_key)
    out, model_used = answer_syllabus_question(
        raw_text=syllabus.raw_text,
        course_title=course_title,
        topic_titles=topic_titles,
        user_message=payload.message,
        history=history,
        language=payload.language,
        client=client,
    )

    crud.append_chat_message(db, syllabus.id, "user", payload.language, payload.message)
    assistant_msg = crud.append_chat_message(
        db, syllabus.id, "assistant", payload.language, out.answer
    )
    return {
        "id": assistant_msg.id,
        "answer": out.answer,
        "grounded_in_syllabus": out.grounded_in_syllabus,
        "referenced_topics": out.referenced_topics,
        "model_used": model_used,
    }


@router.post("/syllabi/compare")
def compare_syllabi_endpoint(
    payload: CompareRequest,
    x_openrouter_api_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    """Compare two or more syllabi and detect shared/overlapping topics."""
    items: list[ComparableSyllabus] = []
    for sid in payload.syllabus_ids:
        s = _get_or_404(db, sid)
        label = (
            f"{s.analysis.course_code or ''} {s.analysis.course_title or s.filename}".strip()
            if s.analysis
            else s.filename
        )
        items.append(
            ComparableSyllabus(
                course_label=label,
                topics=[t.title for t in s.topics],
                raw_excerpt=s.raw_text,
            )
        )

    client = _client_from_header(x_openrouter_api_key)
    out, model_used = compare_syllabi(items, language=payload.language, client=client)
    return {
        "model_used": model_used,
        **out.model_dump(),
    }


@router.get("/syllabi/{syllabus_id}/report")
def download_report_endpoint(
    syllabus_id: int,
    section: str = Query(
        default="complete",
        pattern="^(complete|analysis|summaries|questions|study_plan)$",
    ),
    language: str = Query(default="en", pattern="^(en|ur)$"),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and stream a downloadable bilingual PDF report."""
    s = _get_or_404(db, syllabus_id)
    analysis = s.analysis
    latest_plan = s.study_plans[-1] if s.study_plans else None

    chapters_ctx = []
    for ch in s.chapters or []:
        chapters_ctx.append(
            {
                "title": ch.title,
                "description": ch.description,
                "topics": [
                    {
                        "title": t.title,
                        "subtopics": t.subtopics_json or [],
                        "importance_level": t.importance_level,
                        "difficulty": t.difficulty,
                        "importance_reason": t.importance_reason or "",
                    }
                    for t in ch.topics
                ],
            }
        )

    flat_topics_ctx = [
        {
            "title": t.title,
            "summary": (t.summary_ur or t.summary_en)
            if language == "ur"
            else (t.summary_en or t.summary_ur),
            "simple_explanation": (t.simple_explanation_ur or t.simple_explanation_en)
            if language == "ur"
            else (t.simple_explanation_en or t.simple_explanation_ur),
        }
        for t in (s.topics or [])
    ]

    overall_summary = None
    if analysis:
        overall_summary = (
            (analysis.overall_summary_ur or analysis.overall_summary_en)
            if language == "ur"
            else (analysis.overall_summary_en or analysis.overall_summary_ur)
        )

    ctx = {
        "filename": s.filename,
        "course_title": analysis.course_title if analysis else None,
        "course_code": analysis.course_code if analysis else None,
        "description": analysis.description if analysis else None,
        "objectives": analysis.objectives_json if analysis else [],
        "outcomes": analysis.outcomes_json if analysis else [],
        "references": analysis.references_json if analysis else [],
        "chapters": chapters_ctx,
        "flat_topics": flat_topics_ctx,
        "overall_summary": overall_summary,
        "questions": [
            {
                "question_type": q.question_type,
                "difficulty": q.difficulty,
                "question_text": q.question_text,
                "options": q.options_json or [],
                "correct_answer": q.correct_answer,
                "explanation": q.explanation,
            }
            for q in (s.questions or [])
        ],
        "study_plan": {
            "exam_date": latest_plan.exam_date,
            "daily_hours": latest_plan.daily_hours,
            **(latest_plan.schedule_json or {}),
        }
        if latest_plan
        else None,
    }

    pdf_bytes = build_report_pdf(section_type=section, language=language, context=ctx)
    download_name = f"syllabus_{s.id}_{section}_{language}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{download_name}"'},
    )
