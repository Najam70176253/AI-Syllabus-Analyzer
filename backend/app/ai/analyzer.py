"""Syllabus structure extraction, importance ranking, difficulty, and prerequisite analysis."""

import re

from app.ai.client import OpenRouterClient
from app.ai.schemas import SyllabusAnalysisOutput

_PREDICTION_PHRASES_RE = re.compile(
    r"\b(will (definitely |certainly )?appear in( the)? exam|guaranteed on( the)? exam|"
    r"exam prediction|likely exam question)\b",
    re.IGNORECASE,
)


def sanitize_importance_reason(reason: str) -> str:
    """Ensure importance rationales never make exam appearance predictions."""
    cleaned = reason.strip()
    if not cleaned:
        return "Highlighted due to its prominence and foundational role in the syllabus."
    if _PREDICTION_PHRASES_RE.search(cleaned):
        cleaned = _PREDICTION_PHRASES_RE.sub(
            "holds central coverage in the syllabus", cleaned
        )
    return cleaned


def analyze_syllabus_text(
    raw_text: str,
    detected_language: str,
    output_language: str = "en",
    client: OpenRouterClient | None = None,
) -> tuple[SyllabusAnalysisOutput, str]:
    """Analyze extracted syllabus text into structured chapters, topics, outcomes, and rankings."""
    ai_client = client or OpenRouterClient()
    lang_label = "Urdu (اردو)" if output_language == "ur" else "English"

    system_instruction = (
        "You are an expert university academic syllabus analyzer. "
        "Your job is to extract accurate, strictly grounded syllabus information from the provided document text. "
        "RULES:\n"
        "1. NEVER invent or hallucinate course codes, references, objectives, or topics not supported by the text.\n"
        "2. If course code, description, objectives, outcomes, or references are absent, return null or an empty list [].\n"
        "3. Organize all covered units/chapters and major topics clearly; place comma-separated items or sub-concepts into each topic's subtopics list rather than creating a separate topic object for every phrase.\n"
        "4. Classify each topic's importance_level ('major' or 'minor'), importance_score (0.0 to 1.0), "
        "difficulty ('Beginner', 'Intermediate', or 'Advanced'), prerequisites (topics from earlier in the course), and related_topics.\n"
        "5. For importance_reason, explain WHY the topic is prominent based strictly on syllabus depth, subtopic count, "
        "allocated weeks/credits, or foundational role. NEVER predict exam questions or claim a topic will appear in an exam.\n"
        f"6. Write all extracted summaries/reasons/titles in {lang_label} (preserving exact course codes and standard technical terms where appropriate).\n"
        "7. Keep descriptions and importance_reason (1 concise sentence) crisp and direct without filler prose."
    )

    prompt = (
        f"Detected source document language: {detected_language}\n"
        f"Requested output language: {lang_label}\n\n"
        "Analyze the following syllabus text and extract its complete structured breakdown:\n"
        "--- BEGIN SYLLABUS ---\n"
        f"{raw_text[:60000]}\n"
        "--- END SYLLABUS ---"
    )

    analysis, model_used = ai_client.generate_structured(
        prompt=prompt,
        schema=SyllabusAnalysisOutput,
        system_instruction=system_instruction,
        temperature=0.15,
        max_tokens=3072,
    )

    # Post-process scores & anti-prediction guardrails
    for chapter in analysis.chapters:
        for topic in chapter.topics:
            topic.importance_score = round(min(max(topic.importance_score, 0.0), 1.0), 2)
            topic.importance_reason = sanitize_importance_reason(topic.importance_reason)

    return analysis, model_used
