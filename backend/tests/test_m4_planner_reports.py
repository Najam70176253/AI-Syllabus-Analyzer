"""Milestone 4 tests: study planner scheduling and bilingual RTL PDF export."""

import io
from datetime import date, timedelta

import pdfplumber
import pytest

from app.planner.scheduler import TopicPlanInput, generate_study_schedule
from app.reports.pdf_builder import build_report_pdf, render_report_html
from app.utils.errors import AppError


def test_study_schedule_orders_prerequisites_and_skips_completed():
    topics = [
        TopicPlanInput(
            id=1,
            title="Dynamic Programming",
            difficulty="Advanced",
            importance_level="major",
            importance_score=0.95,
            prerequisites=["Recursion Basics"],
            is_completed=False,
        ),
        TopicPlanInput(
            id=2,
            title="Recursion Basics",
            difficulty="Beginner",
            importance_level="major",
            importance_score=0.85,
            prerequisites=[],
            is_completed=False,
        ),
        TopicPlanInput(
            id=3,
            title="Course Introduction",
            difficulty="Beginner",
            importance_level="minor",
            importance_score=0.3,
            prerequisites=[],
            is_completed=True,
        ),
    ]
    start = date(2026, 12, 20)
    exam = (start + timedelta(days=6)).isoformat()

    plan = generate_study_schedule(
        topics=topics,
        exam_date_str=exam,
        daily_hours=3.0,
        start_date=start,
        language="en",
    )

    assert plan["completed_topics_count"] == 1
    assert plan["pending_topics_count"] == 2
    scheduled_titles = [
        s["title"]
        for d in plan["days"]
        for s in d["sessions"]
        if not s["is_revision"]
    ]
    assert "Course Introduction" not in scheduled_titles
    assert scheduled_titles.index("Recursion Basics") < scheduled_titles.index("Dynamic Programming")
    assert any(s["is_revision"] for d in plan["days"] for s in d["sessions"])


def test_study_schedule_validation_and_urdu_all_completed():
    topics = [
        TopicPlanInput(
            id=1,
            title="Trees",
            difficulty="Intermediate",
            importance_level="major",
            importance_score=0.8,
            prerequisites=[],
            is_completed=True,
        )
    ]
    today = date(2026, 12, 20)
    with pytest.raises(AppError, match="future"):
        generate_study_schedule(topics, today.isoformat(), 2.0, start_date=today)

    with pytest.raises(AppError, match="Daily study hours"):
        generate_study_schedule(topics, (today + timedelta(days=5)).isoformat(), 25.0, start_date=today)

    plan_ur = generate_study_schedule(
        topics, (today + timedelta(days=5)).isoformat(), 2.0, start_date=today, language="ur"
    )
    assert plan_ur["pending_topics_count"] == 0
    assert "مکمل" in plan_ur["advisory"]


def _sample_report_context(urdu: bool = False) -> dict:
    if urdu:
        return {
            "filename": "ai_urdu.pdf",
            "course_title": "مصنوعی ذہانت کا تعارف",
            "course_code": "CS-401",
            "description": "یہ کورس سرچ الگورتھم اور مشین لرننگ کا احاطہ کرتا ہے۔",
            "objectives": ["بنیادی تصورات سمجھنا"],
            "outcomes": ["سادہ ماڈلز تیار کرنا"],
            "references": ["Russell & Norvig — Artificial Intelligence"],
            "chapters": [
                {
                    "title": "باب اول: سرچ الگورتھم",
                    "description": "ابتدائی اور ہیورسٹک سرچ",
                    "topics": [
                        {
                            "title": "A* سرچ الگورتھم",
                            "subtopics": ["ہیورسٹک فنکشن", "قابل قبولیت"],
                            "importance_level": "major",
                            "difficulty": "Intermediate",
                            "importance_reason": "یہ کورس کے اہم ترین موضوعات میں شامل ہے۔",
                        }
                    ],
                }
            ],
            "flat_topics": [
                {
                    "title": "A* سرچ الگورتھم",
                    "summary": "A* لاگت اور تخمینہ دونوں استعمال کرتا ہے۔",
                    "simple_explanation": "یہ نقشے پر مختصر ترین راستہ تلاش کرنے جیسا ہے۔",
                }
            ],
            "overall_summary": "یہ کورس مصنوعی ذہانت کی عملی بنیاد فراہم کرتا ہے۔",
            "questions": [
                {
                    "question_type": "short",
                    "difficulty": "Beginner",
                    "question_text": "ہیورسٹک فنکشن کیا ہوتا ہے؟",
                    "options": [],
                    "correct_answer": "یہ ہدف تک باقی فاصلے کا اندازہ لگاتا ہے۔",
                    "explanation": "یہ سرچ کو تیز بناتا ہے۔",
                }
            ],
            "study_plan": {
                "exam_date": "2027-01-10",
                "daily_hours": 2.5,
                "advisory": "روزانہ باقاعدگی سے مطالعہ کریں۔",
                "days": [
                    {
                        "day_number": 1,
                        "date": "2026-12-20",
                        "total_hours": 2.5,
                        "sessions": [{"title": "A* سرچ الگورتھم", "hours": 2.5}],
                    }
                ],
            },
        }
    return {
        "filename": "cs401.pdf",
        "course_title": "Artificial Intelligence",
        "course_code": "CS-401",
        "description": "Foundations of search, logic, and machine learning.",
        "objectives": ["Understand heuristic search"],
        "outcomes": ["Implement A* search"],
        "references": ["Russell & Norvig"],
        "chapters": [
            {
                "title": "Chapter 1: Search Algorithms",
                "description": "Uninformed and informed search",
                "topics": [
                    {
                        "title": "A* Search",
                        "subtopics": ["Admissible Heuristics"],
                        "importance_level": "major",
                        "difficulty": "Intermediate",
                        "importance_reason": "Foundational to informed search units.",
                    }
                ],
            }
        ],
        "flat_topics": [
            {
                "title": "A* Search",
                "summary": "Combines path cost g(n) and heuristic h(n).",
                "simple_explanation": "Like GPS picking roads that look closest to the destination.",
            }
        ],
        "overall_summary": "A foundational course in AI problem solving.",
        "questions": [
            {
                "question_type": "mcq",
                "difficulty": "Beginner",
                "question_text": "What does A* minimize?",
                "options": ["g(n)", "h(n)", "g(n) + h(n)", "g(n) * h(n)"],
                "correct_answer": "g(n) + h(n)",
                "explanation": "It balances cost so far and estimated remaining cost.",
            }
        ],
        "study_plan": {
            "exam_date": "2027-01-10",
            "daily_hours": 2.5,
            "advisory": "Balanced schedule.",
            "days": [
                {
                    "day_number": 1,
                    "date": "2026-12-20",
                    "total_hours": 2.5,
                    "sessions": [{"title": "A* Search", "hours": 2.5}],
                }
            ],
        },
    }


def test_render_html_rtl_and_ltr():
    html_ur = render_report_html("complete", "ur", _sample_report_context(urdu=True))
    assert 'dir="rtl"' in html_ur
    assert 'lang="ur"' in html_ur
    assert "مصنوعی ذہانت" in html_ur

    html_en = render_report_html("analysis", "en", _sample_report_context(urdu=False))
    assert 'dir="ltr"' in html_en
    assert "Artificial Intelligence" in html_en


def test_build_real_bilingual_pdfs():
    pdf_en = build_report_pdf("complete", "en", _sample_report_context(urdu=False))
    assert pdf_en.startswith(b"%PDF-")
    with pdfplumber.open(io.BytesIO(pdf_en)) as pdf:
        text_en = "\n".join(p.extract_text() or "" for p in pdf.pages)
    assert "Artificial Intelligence" in text_en

    pdf_ur = build_report_pdf("complete", "ur", _sample_report_context(urdu=True))
    assert pdf_ur.startswith(b"%PDF-")
    with pdfplumber.open(io.BytesIO(pdf_ur)) as pdf:
        text_ur = "\n".join(p.extract_text() or "" for p in pdf.pages)
    assert "CS-401" in text_ur
    assert len(text_ur.strip()) > 50
