"""Syllabus-grounded study chatbot."""

from typing import Sequence

from app.ai.client import OpenRouterClient
from app.ai.schemas import ChatbotOutput


def answer_syllabus_question(
    raw_text: str,
    course_title: str | None,
    topic_titles: Sequence[str],
    user_message: str,
    history: Sequence[dict[str, str]] | None = None,
    language: str = "en",
    client: OpenRouterClient | None = None,
) -> tuple[ChatbotOutput, str]:
    """Answer student questions strictly using the uploaded syllabus context."""
    ai_client = client or OpenRouterClient()
    lang_label = "Urdu (اردو)" if language == "ur" else "English"

    system_instruction = (
        "You are an AI Study Assistant grounded strictly in the student's uploaded course syllabus. "
        f"Respond in {lang_label}.\n"
        "RULES:\n"
        "1. Answer questions about course structure, topics, prerequisites, concepts listed in the syllabus, "
        "objectives, outcomes, or study strategy based on the syllabus text.\n"
        "2. If the user asks something completely unrelated to the uploaded syllabus or asks for details not present "
        "(e.g. exam dates not in the document, unrelated subjects), set grounded_in_syllabus=false and politely explain "
        "that the information is not in the uploaded syllabus.\n"
        "3. List any syllabus topic titles you referenced in referenced_topics."
    )

    history_text = ""
    if history:
        recent = history[-6:]
        history_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent)

    prompt = (
        f"Course: {course_title or 'Uploaded Syllabus'}\n"
        f"Topics: {', '.join(topic_titles[:50])}\n"
        f"Response Language: {lang_label}\n\n"
        f"Recent Conversation:\n{history_text or 'None'}\n\n"
        f"Student Question: {user_message}\n\n"
        "Uploaded Syllabus Content:\n"
        f"{raw_text[:50000]}"
    )

    return ai_client.generate_structured(
        prompt=prompt,
        schema=ChatbotOutput,
        system_instruction=system_instruction,
        temperature=0.2,
        max_tokens=1536,
    )
