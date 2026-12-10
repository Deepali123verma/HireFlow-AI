from collections.abc import Generator

from fastapi import HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.db.base import Base


PLACEHOLDER_DATABASE_MARKERS = (
    "//USERNAME:",
    "PASSWORD@",
    "//YOUR_USERNAME:",
)


def database_configuration_error() -> RuntimeError:
    return RuntimeError(
        "DATABASE_URL is missing or still contains placeholders. "
        "Set it in backend/.env, for example: "
        "postgresql://postgres:password@localhost:5432/hireflow_ai"
    )


def is_database_configured() -> bool:
    database_url = settings.database_url
    if not database_url:
        return False
    if not database_url.startswith(("postgresql://", "postgresql+psycopg://", "postgresql+psycopg2://")):
        return False
    return not any(marker in database_url.upper() for marker in PLACEHOLDER_DATABASE_MARKERS)


engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None

if is_database_configured():
    database_url = settings.database_url or ""
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    engine = create_engine(database_url, pool_pre_ping=True)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def create_database_tables() -> None:
    """Import models and create all registered SQLAlchemy tables."""
    if engine is None:
        raise database_configuration_error()

    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Provide a configured PostgreSQL session to FastAPI dependencies."""
    if SessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(database_configuration_error()),
        )

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
