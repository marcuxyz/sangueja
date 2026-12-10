from sqlalchemy.orm import Session

from config.db.database import get_database_url, get_engine, get_session


def test_get_database_url_builds_postgresql_psycopg_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DB_NAME", "sangueja_test")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_USERNAME", "postgres")
    monkeypatch.setenv("DB_PASSWORD", "postgres")
    monkeypatch.setenv("DB_PORT", "5432")

    url = get_database_url()

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "localhost"
    assert url.port == 5432
    assert url.database == "sangueja_test"
    assert url.username == "postgres"


def test_get_database_url_normalizes_database_url_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@db.example.com:5432/app")

    url = get_database_url()

    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.example.com"
    assert url.database == "app"


def test_get_engine_and_session_return_sqlalchemy_instances():
    engine = get_engine()
    with get_session() as session:
        assert isinstance(session, Session)
        assert session.get_bind() is engine
