"""End-to-end FastAPI workflow tests across upload, analysis, AI tools, planner, chat, compare, and PDF export."""

import io
from datetime import date, timedelta
from unittest.mock import patch

import docx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.ai.schemas import (
    ChapterSchema,
    ChatbotOutput,
    QuestionItem,
    SharedTopicItem,
    SummaryOutput,
    SyllabusAnalysisOutput,
    SyllabusComparisonOutput,
    TopicSchema,
    TopicSummaryItem,
    UniqueCourseTopics,
)
from app.db.database import Base, build_engine, get_db
from app.main import create_app


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = docx.Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


@pytest.fixture()
def api_client(tmp_path):
    db_path = tmp_path / "api_test.db"
    engine = build_engine(f"sqlite:///{db_path.as_posix()}")
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    import app.db.models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client

    engine.dispose()


def test_full_syllabus_workflow_and_pdf_export(api_client: TestClient):
    # 1. Invalid file gives clear 400 error
    bad_resp = api_client.post(
        "/api/syllabi/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")},
        data={"workspace_id": "ws1", "output_language": "en", "run_analysis": "false"},
    )
    assert bad_resp.status_code == 400
    assert "empty" in bad_resp.json()["detail"].lower()

    # 2. Upload valid DOCX and run mocked AI analysis
    fake_analysis = SyllabusAnalysisOutput(
        course_title="Software Engineering",
        course_code="SE-302",
        description="SDLC, agile methods, and testing.",
        objectives=["Learn software process models"],
        outcomes=["Design testable software architectures"],
        references=["Ian Sommerville, Software Engineering"],
        chapters=[
            ChapterSchema(
                title="Unit 1: Process Models",
                topics=[
                    TopicSchema(
                        title="Agile & Scrum",
                        subtopics=["Sprints", "Backlogs"],
                        importance_level="major",
                        importance_score=0.9,
                        importance_reason="Core iterative development methodology in the syllabus.",
                        difficulty="Beginner",
                        prerequisites=[],
                        related_topics=["Unit Testing"],
                    ),
                    TopicSchema(
                        title="Integration & Unit Testing",
                        subtopics=["Pytest", "Mocking"],
                        importance_level="major",
                        importance_score=0.85,
                        importance_reason="Crucial verification unit across multiple weeks.",
                        difficulty="Intermediate",
                        prerequisites=["Agile & Scrum"],
                        related_topics=[],
                    ),
                ],
            )
        ],
    )

    docx_bytes = _make_docx_bytes([
        "SE-302 Software Engineering",
        "Unit 1: Agile & Scrum, Integration & Unit Testing",
    ])

    with patch(
        "app.api.routes.analyze_syllabus_text",
        return_value=(fake_analysis, "openrouter/free"),
    ):
        up_resp = api_client.post(
            "/api/syllabi/upload",
            files={
                "file": (
                    "se302.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
            data={"workspace_id": "ws1", "output_language": "en", "run_analysis": "true"},
        )

    assert up_resp.status_code == 200
    syllabus = up_resp.json()
    sid = syllabus["id"]
    assert syllabus["analysis"]["course_code"] == "SE-302"
    assert syllabus["stats"]["total_topics"] == 2
    assert syllabus["stats"]["total_subtopics"] == 4

    # 3. Toggle topic completion -> 50% progress
    first_topic_id = syllabus["topics"][0]["id"]
    tog = api_client.patch(f"/api/topics/{first_topic_id}/toggle", json={"is_completed": True})
    assert tog.status_code == 200
    assert tog.json()["is_completed"] is True

    detail = api_client.get(f"/api/syllabi/{sid}").json()
    assert detail["stats"]["progress_percent"] == 50.0

    # 4. Summarize in Urdu
    fake_summary = SummaryOutput(
        overall_summary="یہ کورس سافٹ ویئر انجینئرنگ کے اصول سکھاتا ہے۔",
        topic_summaries=[
            TopicSummaryItem(
                topic_title="Integration & Unit Testing",
                summary="ٹیسٹنگ سافٹ ویئر کے معیار کو یقینی بناتی ہے۔",
                simple_explanation="ہر حصے کو الگ اور اکٹھا چیک کرنا تاکہ غلطی نہ رہے۔",
            )
        ],
    )
    with patch(
        "app.api.routes.summarize_syllabus",
        return_value=(fake_summary, "openrouter/free"),
    ):
        sum_resp = api_client.post(f"/api/syllabi/{sid}/summarize", json={"language": "ur"})
    assert sum_resp.status_code == 200
    assert "سافٹ ویئر" in sum_resp.json()["analysis"]["overall_summary_ur"]

    # 5. Generate questions
    fake_qs = [
        QuestionItem(
            question_type="mcq",
            difficulty="Intermediate",
            question_text="What is the primary goal of unit testing?",
            options=[
                "Verify individual components",
                "Deploy to production",
                "Design UI colors",
                "Replace requirements",
            ],
            correct_answer="Verify individual components",
            explanation="Unit tests isolate and verify small units of code.",
        )
    ]
    with patch(
        "app.api.routes.generate_questions",
        return_value=(fake_qs, "openrouter/free"),
    ):
        q_resp = api_client.post(
            f"/api/syllabi/{sid}/questions",
            json={
                "topic_id": syllabus["topics"][1]["id"],
                "question_type": "mcq",
                "difficulty": "Intermediate",
                "language": "en",
                "count": 1,
            },
        )
    assert q_resp.status_code == 200
    assert q_resp.json()["generated_count"] == 1

    # 6. Create study plan
    exam_date = (date.today() + timedelta(days=5)).isoformat()
    plan_resp = api_client.post(
        f"/api/syllabi/{sid}/study-plan",
        json={"exam_date": exam_date, "daily_hours": 2.0, "language": "en"},
    )
    assert plan_resp.status_code == 200
    assert plan_resp.json()["pending_topics_count"] == 1

    # 7. Grounded chatbot
    with patch(
        "app.api.routes.answer_syllabus_question",
        return_value=(
            ChatbotOutput(
                answer="Unit testing is covered in Unit 1.",
                grounded_in_syllabus=True,
                referenced_topics=["Integration & Unit Testing"],
            ),
            "openrouter/free",
        ),
    ):
        chat_resp = api_client.post(
            f"/api/syllabi/{sid}/chat",
            json={"message": "Where is unit testing covered?", "language": "en"},
        )
    assert chat_resp.status_code == 200
    assert chat_resp.json()["grounded_in_syllabus"] is True

    # 8. Upload second syllabus without analysis and compare
    docx2 = _make_docx_bytes(["CS-305 Software Testing & QA", "Unit Testing, Regression Testing"])
    up2 = api_client.post(
        "/api/syllabi/upload",
        files={
            "file": (
                "cs305.docx",
                docx2,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"workspace_id": "ws1", "output_language": "en", "run_analysis": "false"},
    )
    assert up2.status_code == 200
    sid2 = up2.json()["id"]

    with patch(
        "app.api.routes.compare_syllabi",
        return_value=(
            SyllabusComparisonOutput(
                shared_topics=[
                    SharedTopicItem(
                        topic_name="Unit Testing",
                        courses_present=["SE-302 Software Engineering", "cs305.docx"],
                        similarity_note="Both syllabi cover automated unit testing.",
                    )
                ],
                unique_topics_by_course=[
                    UniqueCourseTopics(course_label="SE-302", unique_topics=["Agile & Scrum"])
                ],
                summary="Both courses overlap on software testing.",
            ),
            "openrouter/free",
        ),
    ):
        cmp_resp = api_client.post(
            "/api/syllabi/compare",
            json={"syllabus_ids": [sid, sid2], "language": "en"},
        )
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.json()["shared_topics"]) == 1

    # 9. Download Urdu PDF report
    rep_resp = api_client.get(f"/api/syllabi/{sid}/report?section=complete&language=ur")
    assert rep_resp.status_code == 200
    assert rep_resp.headers["content-type"] == "application/pdf"
    assert rep_resp.content.startswith(b"%PDF-")

    # 10. Delete syllabus
    del_resp = api_client.delete(f"/api/syllabi/{sid}")
    assert del_resp.status_code == 200
    assert api_client.get(f"/api/syllabi/{sid}").status_code == 404
