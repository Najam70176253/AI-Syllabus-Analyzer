"""Realistic prerequisite-aware personalized study schedule generator."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable, List, Sequence

from app.utils.errors import AppError

_DIFFICULTY_HOURS = {
    "Beginner": 1.5,
    "Intermediate": 2.5,
    "Advanced": 4.0,
}


@dataclass
class TopicPlanInput:
    """Topic input required for study scheduling."""

    id: int
    title: str
    difficulty: str
    importance_level: str
    importance_score: float
    prerequisites: List[str]
    is_completed: bool = False


def estimate_topic_hours(topic: TopicPlanInput) -> float:
    """Estimate realistic study hours from difficulty and syllabus prominence."""
    base = _DIFFICULTY_HOURS.get(topic.difficulty, 2.5)
    importance_bonus = 0.75 if topic.importance_level == "major" else 0.25
    score_bonus = round(min(max(topic.importance_score, 0.0), 1.0) * 0.75, 2)
    return round(base + importance_bonus + score_bonus, 1)


def _order_topics(topics: Sequence[TopicPlanInput]) -> list[TopicPlanInput]:
    """Order topics respecting prerequisites first, then importance and difficulty."""
    diff_rank = {"Advanced": 3, "Intermediate": 2, "Beginner": 1}
    imp_rank = {"major": 2, "minor": 1}

    remaining = list(topics)
    ordered: list[TopicPlanInput] = []
    placed_titles: set[str] = set()

    while remaining:
        ready = [
            t
            for t in remaining
            if all(
                p.strip().lower() in placed_titles
                or not any(p.strip().lower() == r.title.strip().lower() for r in remaining)
                for p in t.prerequisites
            )
        ]
        if not ready:
            # Cycle or external prerequisite fallback
            ready = remaining

        ready.sort(
            key=lambda t: (
                imp_rank.get(t.importance_level, 1),
                t.importance_score,
                diff_rank.get(t.difficulty, 2),
            ),
            reverse=True,
        )
        chosen = ready[0]
        ordered.append(chosen)
        placed_titles.add(chosen.title.strip().lower())
        remaining.remove(chosen)

    return ordered


def generate_study_schedule(
    topics: Sequence[TopicPlanInput],
    exam_date_str: str,
    daily_hours: float,
    completed_topic_ids: Iterable[int] | None = None,
    start_date: date | None = None,
    language: str = "en",
) -> dict:
    """Build a day-by-day study schedule prioritizing important and prerequisite topics."""
    try:
        exam_dt = date.fromisoformat(exam_date_str)
    except ValueError as exc:
        raise AppError("Invalid examination date format. Expected YYYY-MM-DD.") from exc

    today = start_date or date.today()
    days_remaining = (exam_dt - today).days
    if days_remaining < 1:
        raise AppError("Examination date must be at least 1 day in the future.")

    if daily_hours <= 0 or daily_hours > 16:
        raise AppError("Daily study hours must be between 0.5 and 16 hours.")

    completed_set = set(completed_topic_ids or [])
    pending_topics = [
        t for t in topics if not t.is_completed and t.id not in completed_set
    ]

    if not pending_topics:
        msg = (
            "تمام موضوعات مکمل ہو چکے ہیں! امتحان سے پہلے نظرِ ثانی اور مشقی سوالات حل کریں۔"
            if language == "ur"
            else "All topics are already marked completed! Use remaining days for light revision and practice questions."
        )
        return {
            "exam_date": exam_dt.isoformat(),
            "start_date": today.isoformat(),
            "total_days": days_remaining,
            "daily_hours": daily_hours,
            "pending_topics_count": 0,
            "completed_topics_count": len(topics),
            "total_required_hours": 0.0,
            "total_available_hours": round(days_remaining * daily_hours, 1),
            "feasibility_status": "comfortable",
            "advisory": msg,
            "days": [],
        }

    ordered = _order_topics(pending_topics)
    topic_queue = [
        {
            "topic_id": t.id,
            "title": t.title,
            "difficulty": t.difficulty,
            "importance_level": t.importance_level,
            "hours_left": estimate_topic_hours(t),
            "total_hours": estimate_topic_hours(t),
        }
        for t in ordered
    ]

    total_required = round(sum(item["hours_left"] for item in topic_queue), 1)
    total_available = round(days_remaining * daily_hours, 1)

    # Reserve revision days when schedule allows (>= 4 days and enough slack)
    revision_days = 1 if days_remaining >= 4 else 0
    if days_remaining >= 10 and total_available > total_required * 1.25:
        revision_days = max(2, round(days_remaining * 0.15))
    study_days_count = max(1, days_remaining - revision_days)

    # If tight/overloaded, stretch effective hours per day proportionally in display note
    # while filling available study_days_count cleanly
    effective_daily_cap = daily_hours
    if total_required > study_days_count * daily_hours:
        effective_daily_cap = round(total_required / study_days_count, 1)

    days_output: list[dict] = []
    q_idx = 0

    for day_offset in range(study_days_count):
        current_day = today + timedelta(days=day_offset)
        day_budget = effective_daily_cap
        sessions: list[dict] = []

        while day_budget > 0.05 and q_idx < len(topic_queue):
            item = topic_queue[q_idx]
            alloc = round(min(day_budget, item["hours_left"]), 1)
            if alloc <= 0:
                q_idx += 1
                continue

            item["hours_left"] = round(item["hours_left"] - alloc, 1)
            day_budget = round(day_budget - alloc, 1)

            sessions.append(
                {
                    "topic_id": item["topic_id"],
                    "title": item["title"],
                    "hours": alloc,
                    "difficulty": item["difficulty"],
                    "importance_level": item["importance_level"],
                    "is_revision": False,
                }
            )
            if item["hours_left"] <= 0.05:
                q_idx += 1

        if sessions:
            days_output.append(
                {
                    "day_number": day_offset + 1,
                    "date": current_day.isoformat(),
                    "total_hours": round(sum(s["hours"] for s in sessions), 1),
                    "sessions": sessions,
                }
            )

    # Append revision days at the end
    rev_title = "نظرِ ثانی اور مشقی سوالات" if language == "ur" else "Revision & Practice Questions"
    for r_idx in range(revision_days):
        rev_day = today + timedelta(days=study_days_count + r_idx)
        days_output.append(
            {
                "day_number": len(days_output) + 1,
                "date": rev_day.isoformat(),
                "total_hours": daily_hours,
                "sessions": [
                    {
                        "topic_id": None,
                        "title": rev_title,
                        "hours": daily_hours,
                        "difficulty": "Intermediate",
                        "importance_level": "major",
                        "is_revision": True,
                    }
                ],
            }
        )

    if total_required <= total_available * 0.85:
        status = "comfortable"
        advisory = (
            "آپ کا شیڈول متوازن ہے اور امتحان سے پہلے نظرِ ثانی کا مناسب وقت موجود ہے۔"
            if language == "ur"
            else "Your schedule is well-balanced with dedicated time for revision before the exam."
        )
    elif total_required <= total_available:
        status = "tight"
        advisory = (
            "وقت محدود ہے؛ اہم اور بنیادی موضوعات کو ترجیح دیں اور روزانہ کا ہدف پورا کریں۔"
            if language == "ur"
            else "Schedule is tight. Stay consistent with daily hours and prioritize major topics first."
        )
    else:
        status = "overloaded"
        advisory = (
            f"مکمل کورس کے لیے {total_required} گھنٹے درکار ہیں جبکہ دستیاب وقت {total_available} گھنٹے ہے۔ اہم موضوعات پر توجہ دیں یا روزانہ مطالعے کا وقت بڑھائیں۔"
            if language == "ur"
            else (
                f"Estimated workload ({total_required}h) exceeds available capacity ({total_available}h). "
                "Consider increasing daily study hours or focusing on major topics first."
            )
        )

    return {
        "exam_date": exam_dt.isoformat(),
        "start_date": today.isoformat(),
        "total_days": days_remaining,
        "daily_hours": daily_hours,
        "pending_topics_count": len(pending_topics),
        "completed_topics_count": len(topics) - len(pending_topics),
        "total_required_hours": total_required,
        "total_available_hours": total_available,
        "feasibility_status": status,
        "advisory": advisory,
        "days": days_output,
    }
