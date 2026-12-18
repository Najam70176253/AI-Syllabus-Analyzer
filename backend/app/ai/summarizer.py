"""Bilingual course & topic summarization and English/Urdu translation."""

from app.ai.client import OpenRouterClient
from app.ai.schemas import SummaryOutput, TranslationOutput


def summarize_syllabus(
    raw_text: str,
    topic_titles: list[str],
    language: str = "en",
    client: OpenRouterClient | None = None,
) -> tuple[SummaryOutput, str]:
    """Generate overall course summary, topic summaries, and simple concept explanations."""
    ai_client = client or OpenRouterClient()
    lang_label = "Urdu (اردو)" if language == "ur" else "English"

    system_instruction = (
        "You are an academic tutor helping university students understand their syllabus. "
        f"Generate all text in clear, natural {lang_label}. "
        "Base every summary strictly on the provided syllabus content—do not introduce unrelated concepts. "
        "For each requested topic, provide:\n"
        "- summary: a concise academic overview grounded in the syllabus.\n"
        "- simple_explanation: a beginner-friendly intuitive explanation of difficult concepts using plain language."
    )

    topics_block = "\n".join(f"- {t}" for t in topic_titles[:40])
    prompt = (
        f"Target language: {lang_label}\n\n"
        "Topics to summarize (use the exact topic_title strings provided below):\n"
        f"{topics_block}\n\n"
        "Syllabus Content:\n"
        f"{raw_text[:55000]}"
    )

    return ai_client.generate_structured(
        prompt=prompt,
        schema=SummaryOutput,
        system_instruction=system_instruction,
        temperature=0.25,
        max_tokens=4096,
    )


def translate_content(
    text: str,
    target_language: str,
    client: OpenRouterClient | None = None,
) -> tuple[str, str]:
    """Translate syllabus text or summaries cleanly between English and Urdu."""
    ai_client = client or OpenRouterClient()
    lang_label = "Urdu (اردو)" if target_language == "ur" else "English"

    system_instruction = (
        f"You are a bilingual English/Urdu academic translator. "
        f"Translate the given syllabus text accurately into natural {lang_label}, "
        "preserving formatting, bullet points, course codes, and technical meaning without adding or omitting content."
    )

    prompt = f"Translate into {lang_label}:\n\n{text[:40000]}"
    out, model_used = ai_client.generate_structured(
        prompt=prompt,
        schema=TranslationOutput,
        system_instruction=system_instruction,
        temperature=0.1,
        max_tokens=2048,
    )
    return out.translated_text.strip(), model_used
