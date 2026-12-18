"""AI practice question generator with bilingual support and deduplication."""

import re
from typing import Sequence

from app.ai.client import OpenRouterClient
from app.ai.schemas import QuestionItem, QuestionSetOutput


def _normalize_question(text: str) -> str:
    return re.sub(r"[\W_]+", " ", text.lower()).strip()


def _is_duplicate(candidate: str, seen_normalized: list[str]) -> bool:
    norm = _normalize_question(candidate)
    if not norm:
        return True
    if norm in seen_normalized:
        return True
    cand_tokens = set(norm.split())
    if not cand_tokens:
        return True
    for prev in seen_normalized:
        prev_tokens = set(prev.split())
        if not prev_tokens:
            continue
        overlap = len(cand_tokens & prev_tokens) / max(len(cand_tokens | prev_tokens), 1)
        if overlap >= 0.82:
            return True
    return False


def generate_questions(
    raw_text: str,
    topic_title: str,
    subtopics: Sequence[str],
    question_type: str = "mcq",
    difficulty: str = "Intermediate",
    language: str = "en",
    count: int = 5,
    existing_questions: Sequence[str] | None = None,
    client: OpenRouterClient | None = None,
) -> tuple[list[QuestionItem], str]:
    """Generate deduplicated English or Urdu practice questions anchored to a topic."""
    ai_client = client or OpenRouterClient()
    lang_label = "Urdu (اردو)" if language == "ur" else "English"
    q_type = question_type.lower()
    if q_type not in {"mcq", "short", "long", "conceptual"}:
        q_type = "mcq"

    seen = [_normalize_question(q) for q in (existing_questions or []) if q.strip()]
    existing_block = (
        "\n".join(f"- {q}" for q in (existing_questions or [])[:30])
        if existing_questions
        else "None"
    )

    system_instruction = (
        "You are a university assessment author. "
        f"Generate exactly {count} high-quality {q_type.upper()} practice questions at '{difficulty}' difficulty "
        f"in {lang_label}, strictly grounded in the provided syllabus topic and source text.\n"
        "RULES:\n"
        "1. Every question MUST be directly relevant to the selected topic and syllabus content.\n"
        "2. For 'mcq', provide exactly 4 distinct options and clearly specify correct_answer matching one option.\n"
        "3. For 'short', 'long', or 'conceptual', leave options as [] and provide a thorough model correct_answer.\n"
        "4. Always include a helpful explanation.\n"
        "5. Do NOT repeat or paraphrase any question from the existing questions list."
    )

    sub_str = ", ".join(subtopics) if subtopics else "General topic scope"
    prompt = (
        f"Topic: {topic_title}\n"
        f"Subtopics: {sub_str}\n"
        f"Question Type: {q_type}\n"
        f"Difficulty: {difficulty}\n"
        f"Output Language: {lang_label}\n"
        f"Count: {count}\n\n"
        f"Existing questions to AVOID duplicating:\n{existing_block}\n\n"
        "Relevant Syllabus Context:\n"
        f"{raw_text[:45000]}"
    )

    output, model_used = ai_client.generate_structured(
        prompt=prompt,
        schema=QuestionSetOutput,
        system_instruction=system_instruction,
        temperature=0.35,
        max_tokens=3072,
    )

    unique_items: list[QuestionItem] = []
    for item in output.questions:
        if _is_duplicate(item.question_text, seen):
            continue
        item.question_type = q_type  # enforce requested type
        item.difficulty = difficulty if difficulty in {"Beginner", "Intermediate", "Advanced"} else item.difficulty
        if q_type != "mcq":
            item.options = []
        seen.append(_normalize_question(item.question_text))
        unique_items.append(item)

    return unique_items, model_used
