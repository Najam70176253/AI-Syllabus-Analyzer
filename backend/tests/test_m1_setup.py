"""Milestone 1 smoke tests: settings, database schema, and FastAPI healthcheck."""

from fastapi.testclient import TestClient
from sqlalchemy import inspect

from app.db.database import Base, build_engine
from app.main import create_app


def test_healthcheck_endpoint():
    """Healthcheck returns 200 OK with expected keys."""
    app = create_app()
    with TestClient(app) as client:
        resp = client.get("/api/health")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["status"] == "ok"
    assert payload["app"] == "AI Syllabus Analyzer"
    assert "ai_configured" in payload
    assert payload["primary_model"] == "openrouter/free"


def test_database_tables_created(tmp_path):
    """All core ORM tables are created cleanly on an empty SQLite DB."""
    db_file = tmp_path / "test_m1.db"
    engine = build_engine(f"sqlite:///{db_file.as_posix()}")
    import app.db.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    expected = {
        "syllabi",
        "syllabus_analyses",
        "chapters",
        "topics",
        "generated_questions",
        "study_plans",
        "chat_messages",
    }
    assert expected.issubset(tables)
    engine.dispose()
