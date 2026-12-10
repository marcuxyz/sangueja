from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy.exc import OperationalError

from config.db.database import get_engine

ALEMBIC_INI_PATH = Path(__file__).resolve().parents[3] / "alembic.ini"


def make_alembic_config() -> Config:
    return Config(str(ALEMBIC_INI_PATH))


def test_alembic_has_single_linear_head():
    config = make_alembic_config()
    script = ScriptDirectory.from_config(config)

    heads = script.get_heads()
    revisions = [rev.revision for rev in script.walk_revisions()]

    assert heads == ["0002_evolve_schema"]
    assert revisions == ["0002_evolve_schema", "0001_initial_schema"]


def test_alembic_offline_upgrade_and_downgrade():
    config = make_alembic_config()

    command.upgrade(config, "head", sql=True)
    command.downgrade(config, "0002_evolve_schema:base", sql=True)


def test_alembic_online_upgrade_check_and_downgrade(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("DB_NAME", "sangueja_test")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PASSWORD", "postgres")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_USERNAME", "postgres")

    try:
        with get_engine().connect():
            pass
    except OperationalError as error:
        pytest.skip(f"PostgreSQL de teste indisponível: {error}")

    config = make_alembic_config()
    command.downgrade(config, "base")
    try:
        command.upgrade(config, "head")
        command.check(config)
    finally:
        command.downgrade(config, "base")
