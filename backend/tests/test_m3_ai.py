"""Milestone 3 independent tests for AI modules, schemas, fallbacks, and deduplication."""

import json
import os
from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.ai.analyzer import analyze_syllabus_text, sanitize_importance_reason
from app.ai.chatbot import answer_syllabus_question
from app.ai.client import OpenRouterClient, close_http_client, get_shared_http_client
from app.ai.questions import generate_questions
from app.ai.schemas import (
    ChapterSchema,
    ChatbotOutput,
    QuestionItem,
    QuestionSetOutput,
    SummaryOutput,
    SyllabusAnalysisOutput,
    SyllabusComparisonOutput,
    TopicSchema,
    TopicSummaryItem,
    TranslationOutput,
)
from app.ai.summarizer import summarize_syllabus, translate_content
from app.comparison.comparator import ComparableSyllabus, compare_syllabi
from app.config import get_settings
from app.utils.errors import AIServiceError


def _mock_chat_response(content: str, status_code: int = 200) -> MagicMock:
    resp = MagicMock(status_code=status_code, text=content)
    resp.json.return_value = {"choices": [{"message": {"content": content}}]}
    return resp


def test_missing_api_key_raises_clear_error():
    client = OpenRouterClient(api_key="")
    assert client.is_configured() is False
    with pytest.raises(AIServiceError, match="OpenRouter API key is not configured"):
        client.generate_structured("hi", TranslationOutput, "sys")


def test_fallback_model_used_when_primary_fails():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = "nvidia/nemotron-3.5-super-vl:free"

    mock_http = MagicMock()

    def side_effect(url, headers, json):
        if json["model"] == "openrouter/free":
            raise RuntimeError("primary quota exceeded")
        return _mock_chat_response('{"translated_text": "مرحبا / سلام"}')

    mock_http.post.side_effect = side_effect
    client._client = mock_http

    result, used_model = client.generate_structured("translate", TranslationOutput, "sys")
    assert used_model == "nvidia/nemotron-3.5-super-vl:free"
    assert "سلام" in result.translated_text


def test_markdown_fenced_and_think_wrapped_json_parsed():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = ""

    raw = (
        "<think>Thinking about translation...</think>\n"
        "```json\n"
        + json.dumps({"translated_text": "ہیلو"})
        + "\n```"
    )
    mock_http = MagicMock()
    mock_http.post.return_value = _mock_chat_response(raw)
    client._client = mock_http

    result, used_model = client.generate_structured("translate", TranslationOutput, "sys")
    assert used_model == "openrouter/free"
    assert result.translated_text == "ہیلو"


def test_reasoning_disabled_and_max_tokens_sent():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = ""

    mock_http = MagicMock()
    mock_http.post.return_value = _mock_chat_response('{"translated_text": "OK"}')
    client._client = mock_http

    result, used_model = client.generate_structured(
        "translate", TranslationOutput, "sys", max_tokens=1536
    )
    assert used_model == "openrouter/free"
    assert result.translated_text == "OK"
    sent_payload = mock_http.post.call_args.kwargs["json"]
    assert sent_payload["reasoning"] == {"enabled": False}
    assert sent_payload["max_tokens"] == 1536
    assert sent_payload["response_format"] == {"type": "json_object"}


def test_read_timeout_switches_to_fallback_immediately_without_retry():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = "nvidia/nemotron-3.5-super-vl:free"

    called_models: list[str] = []

    def side_effect(url, headers, json):
        called_models.append(json["model"])
        if json["model"] == "openrouter/free":
            raise httpx.ReadTimeout("primary read timeout")
        return _mock_chat_response('{"translated_text": "Fallback OK"}')

    mock_http = MagicMock()
    mock_http.post.side_effect = side_effect
    client._client = mock_http

    result, used_model = client.generate_structured("translate", TranslationOutput, "sys")
    assert used_model == "nvidia/nemotron-3.5-super-vl:free"
    assert result.translated_text == "Fallback OK"
    assert called_models == ["openrouter/free", "nvidia/nemotron-3.5-super-vl:free"]


def test_transient_429_retries_once_quickly_then_succeeds():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = "nvidia/nemotron-3.5-super-vl:free"

    rate_limited = MagicMock(status_code=429, text='{"error":{"message":"Rate limited"}}')
    rate_limited.json.return_value = {"error": {"message": "Rate limited"}}
    ok_resp = _mock_chat_response('{"translated_text": "Recovered"}')

    mock_http = MagicMock()
    mock_http.post.side_effect = [rate_limited, ok_resp]
    client._client = mock_http

    with patch("app.ai.client.time.sleep") as sleep_fn:
        result, used_model = client.generate_structured("translate", TranslationOutput, "sys")

    assert used_model == "openrouter/free"
    assert result.translated_text == "Recovered"
    assert mock_http.post.call_count == 2
    sleep_fn.assert_called_once_with(0.5)


def test_reasoning_param_400_retries_without_reasoning():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = ""

    bad_resp = MagicMock(
        status_code=400,
        text='{"error":{"message":"reasoning parameter is not supported"}}',
    )
    ok_resp = _mock_chat_response('{"translated_text": "OK"}')

    mock_http = MagicMock()
    mock_http.post.side_effect = [bad_resp, ok_resp]
    client._client = mock_http

    result, _ = client.generate_structured("translate", TranslationOutput, "sys")
    assert result.translated_text == "OK"
    assert mock_http.post.call_count == 2
    assert "reasoning" in mock_http.post.call_args_list[0].kwargs["json"]
    assert "reasoning" not in mock_http.post.call_args_list[1].kwargs["json"]
    assert mock_http.post.call_args_list[1].kwargs["json"]["response_format"] == {"type": "json_object"}


def test_compact_schema_preserves_title_property_names():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = ""

    mock_http = MagicMock()
    mock_http.post.return_value = _mock_chat_response(
        json.dumps(
            {
                "course_title": "Algorithms",
                "chapters": [
                    {
                        "title": "Unit 1",
                        "topics": [
                            {
                                "title": "Sorting",
                                "importance_reason": "Foundational algorithmic unit.",
                            }
                        ],
                    }
                ],
            }
        )
    )
    client._client = mock_http

    result, _ = client.generate_structured("analyze", SyllabusAnalysisOutput, "sys")
    assert result.chapters[0].title == "Unit 1"
    assert result.chapters[0].topics[0].title == "Sorting"
    sys_msg = mock_http.post.call_args.kwargs["json"]["messages"][0]["content"]
    assert '"title":"string"' in sys_msg
    assert '"properties":' not in sys_msg


def test_shared_http_client_reuse_and_shutdown_cleanup():
    close_http_client()
    c1 = get_shared_http_client()
    c2 = get_shared_http_client()
    assert c1 is c2
    assert c1.is_closed is False
    close_http_client()
    assert c1.is_closed is True
    c3 = get_shared_http_client()
    assert c3 is not c1
    close_http_client()


def test_response_format_400_retries_without_response_format():
    client = OpenRouterClient(api_key="fake-key")
    client.primary_model = "openrouter/free"
    client.fallback_model = ""

    bad_resp = MagicMock(
        status_code=400,
        text='{"error":{"message":"response_format is not supported by this model"}}',
    )
    ok_resp = _mock_chat_response('{"translated_text": "OK"}')

    mock_http = MagicMock()
    mock_http.post.side_effect = [bad_resp, ok_resp]
    client._client = mock_http

    result, _ = client.generate_structured("translate", TranslationOutput, "sys")
    assert result.translated_text == "OK"
    assert mock_http.post.call_count == 2
    assert "response_format" in mock_http.post.call_args_list[0].kwargs["json"]
    assert "response_format" not in mock_http.post.call_args_list[1].kwargs["json"]


def test_all_models_failing_raises_ai_service_error():
    client = OpenRouterClient(api_key="fake-key")
    mock_http = MagicMock()
    mock_http.post.side_effect = RuntimeError("network down")
    client._client = mock_http

    with pytest.raises(AIServiceError, match="AI analysis failed"):
        client.generate_structured("test", TranslationOutput, "sys")


def test_sanitize_importance_reason_strips_exam_predictions():
    raw = "This topic will definitely appear in the exam and is foundational."
    cleaned = sanitize_importance_reason(raw)
    assert "will definitely appear in the exam" not in cleaned.lower()
    assert "central coverage" in cleaned.lower()


def test_analyzer_clamps_scores_and_preserves_structure():
    fake_output = SyllabusAnalysisOutput(
        course_title="Database Systems",
        course_code="CS-220",
        description="Relational databases and SQL",
        objectives=["Understand relational modeling"],
        outcomes=["Write normalized schemas"],
        references=["Silberschatz Database System Concepts"],
        chapters=[
            ChapterSchema(
                title="Chapter 1: Normalization",
                topics=[
                    TopicSchema(
                        title="Third Normal Form (3NF)",
                        subtopics=["Functional Dependencies", "BCNF"],
                        importance_level="major",
                        importance_score=1.4,  # intentionally out of range
                        importance_reason="This topic is likely exam question and core to schema design.",
                        difficulty="Intermediate",
                        prerequisites=["ER Modeling"],
                        related_topics=["SQL Joins"],
                    )
                ],
            )
        ],
    )

    mock_client = MagicMock(spec=OpenRouterClient)
    mock_client.generate_structured.return_value = (fake_output, "openrouter/free")

    analysis, model_used = analyze_syllabus_text(
        "CS-220 Database Systems syllabus...", "en", "en", client=mock_client
    )
    assert model_used == "openrouter/free"
    topic = analysis.chapters[0].topics[0]
    assert topic.importance_score == 1.0
    assert "likely exam question" not in topic.importance_reason.lower()


def test_summarizer_and_translator_bilingual():
    mock_client = MagicMock(spec=OpenRouterClient)
    mock_client.generate_structured.return_value = (
        SummaryOutput(
            overall_summary="یہ کورس ڈیٹا سٹرکچرز کے بنیادی تصورات سکھاتا ہے۔",
            topic_summaries=[
                TopicSummaryItem(
                    topic_title="Trees",
                    summary="ٹریز غیر خطی ڈیٹا سٹرکچر ہیں۔",
                    simple_explanation="اسے خاندانی شجرے کی طرح سمجھیں جہاں ایک جڑ سے شاخیں نکلتی ہیں۔",
                )
            ],
        ),
        "openrouter/free",
    )

    summary, _ = summarize_syllabus("Trees and Graphs...", ["Trees"], language="ur", client=mock_client)
    assert "ڈیٹا" in summary.overall_summary
    assert len(summary.topic_summaries) == 1

    mock_client.generate_structured.return_value = (
        TranslationOutput(translated_text="بائنری سرچ ٹری"),
        "openrouter/free",
    )
    translated, _ = translate_content("Binary Search Tree", "ur", client=mock_client)
    assert translated == "بائنری سرچ ٹری"


def test_question_generator_deduplicates_against_existing_and_batch():
    mock_client = MagicMock(spec=OpenRouterClient)
    mock_client.generate_structured.return_value = (
        QuestionSetOutput(
            questions=[
                QuestionItem(
                    question_type="mcq",
                    difficulty="Beginner",
                    question_text="What is the time complexity of binary search?",
                    options=["O(1)", "O(log n)", "O(n)", "O(n^2)"],
                    correct_answer="O(log n)",
                    explanation="Each step halves the search space.",
                ),
                QuestionItem(
                    question_type="mcq",
                    difficulty="Beginner",
                    question_text="What is the time complexity of binary search?!",  # near duplicate
                    options=["O(1)", "O(log n)", "O(n)", "O(n^2)"],
                    correct_answer="O(log n)",
                    explanation="Duplicate.",
                ),
                QuestionItem(
                    question_type="mcq",
                    difficulty="Beginner",
                    question_text="Which data structure uses LIFO ordering?",
                    options=["Queue", "Stack", "Heap", "Graph"],
                    correct_answer="Stack",
                    explanation="Last-In First-Out.",
                ),
            ]
        ),
        "openrouter/free",
    )

    questions, _ = generate_questions(
        raw_text="Binary search and stack operations...",
        topic_title="Searching & Stacks",
        subtopics=["Binary Search", "Stack"],
        question_type="mcq",
        difficulty="Beginner",
        language="en",
        count=2,
        existing_questions=["What is the time complexity of binary search?"],
        client=mock_client,
    )
    assert len(questions) == 1
    assert questions[0].question_text == "Which data structure uses LIFO ordering?"


def test_chatbot_and_comparison():
    mock_client = MagicMock(spec=OpenRouterClient)
    mock_client.generate_structured.return_value = (
        ChatbotOutput(
            answer="This syllabus covers Normalization and SQL Indexing.",
            grounded_in_syllabus=True,
            referenced_topics=["Normalization"],
        ),
        "openrouter/free",
    )
    chat_out, _ = answer_syllabus_question(
        "Database syllabus text", "CS-220", ["Normalization"], "What does this cover?", client=mock_client
    )
    assert chat_out.grounded_in_syllabus is True

    mock_client.generate_structured.return_value = (
        SyllabusComparisonOutput(
            shared_topics=[],
            unique_topics_by_course=[],
            summary="Both courses share SQL fundamentals.",
        ),
        "openrouter/free",
    )
    comp_out, _ = compare_syllabi(
        [
            ComparableSyllabus("CS-220", ["SQL"], "SQL basics"),
            ComparableSyllabus("IT-310", ["SQL", "NoSQL"], "SQL and NoSQL"),
        ],
        client=mock_client,
    )
    assert "SQL" in comp_out.summary


@pytest.mark.skipif(
    not (os.getenv("OPENROUTER_API_KEY") or get_settings().openrouter_api_key.strip()),
    reason="OPENROUTER_API_KEY not set in environment or .env",
)
def test_live_openrouter_smoke():
    """Runs against real OpenRouter API when OPENROUTER_API_KEY is configured."""
    out, model = translate_content("Course Objectives: Learn Python.", "ur")
    assert model
    assert len(out) > 0

    analysis, analysis_model = analyze_syllabus_text(
        raw_text=(
            "Course Code: CS-101\n"
            "Course Title: Introduction to Programming\n"
            "Chapter 1: Variables and Control Flow\n"
            "Topics: Variables, Loops, Functions\n"
        ),
        detected_language="en",
        output_language="en",
    )
    assert analysis_model
    assert len(analysis.chapters) >= 1
