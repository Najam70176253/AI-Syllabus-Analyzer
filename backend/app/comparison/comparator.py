"""Multi-syllabus comparison and topic overlap detection."""

from dataclasses import dataclass
from typing import Sequence

from app.ai.client import OpenRouterClient
from app.ai.schemas import SyllabusComparisonOutput


@dataclass
class ComparableSyllabus:
    """Input summary for comparing one syllabus against others."""

    course_label: str
    topics: list[str]
    raw_excerpt: str


def compare_syllabi(
    syllabi: Sequence[ComparableSyllabus],
    language: str = "en",
    client: OpenRouterClient | None = None,
) -> tuple[SyllabusComparisonOutput, str]:
    """Compare two or more syllabi to identify shared topics and differences."""
    ai_client = client or OpenRouterClient()
    lang_label = "Urdu (اردو)" if language == "ur" else "English"

    system_instruction = (
        "You are a university curriculum analyst comparing multiple course syllabi. "
        f"Write your findings in {lang_label}. "
        "Identify genuine topic overlaps (even when worded differently or in English vs Urdu) "
        "and clearly list topics unique to each course."
    )

    blocks: list[str] = []
    for item in syllabi:
        topics_str = ", ".join(item.topics[:40]) if item.topics else "None extracted"
        blocks.append(
            f"=== {item.course_label} ===\n"
            f"Extracted Topics: {topics_str}\n"
            f"Syllabus Excerpt:\n{item.raw_excerpt[:12000]}"
        )

    prompt = (
        f"Compare the following {len(syllabi)} syllabi in {lang_label}:\n\n"
        + "\n\n".join(blocks)
    )

    return ai_client.generate_structured(
        prompt=prompt,
        schema=SyllabusComparisonOutput,
        system_instruction=system_instruction,
        temperature=0.15,
        max_tokens=3072,
    )
