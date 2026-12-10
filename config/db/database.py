import os

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, URL, make_url
from sqlalchemy.orm import Session, sessionmaker

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

_ENGINES: dict[tuple[str, int], Engine] = {}


def get_database_url(env: str | None = None) -> URL:
    """Build the SQLAlchemy database URL from DATABASE_URL or DB_* env vars."""
    raw_url = os.getenv("DATABASE_URL")
    if raw_url and env is None:
        url = make_url(raw_url)
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg")
        return url

    target_env = env or os.getenv("APP_ENV", "development")
    return URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USERNAME", "postgres"),
        password=os.getenv("DB_PASSWORD", "postgres"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", f"sangueja_{target_env}"),
    )


def get_engine(env: str | None = None) -> Engine:
    """Return a cached SQLAlchemy Engine for the target environment."""
    url = get_database_url(env)
    pool_size = int(os.getenv("DATABASE_POOL", "20"))
    cache_key = (url.render_as_string(hide_password=False), pool_size)
    if cache_key not in _ENGINES:
        _ENGINES[cache_key] = create_engine(
            url,
            pool_size=pool_size,
            pool_pre_ping=True,
        )
    return _ENGINES[cache_key]


def get_session(env: str | None = None) -> Session:
    """Create a new SQLAlchemy ORM Session."""
    factory = sessionmaker(bind=get_engine(env), expire_on_commit=False)
    return factory()
