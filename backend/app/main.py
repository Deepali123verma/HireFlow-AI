from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import create_database_tables, get_db
from app.routers.candidates import router as candidates_router
from app.routers.jobs import router as jobs_router
from app.routers.chat import router as chat_router
from app.routers.auth import router as auth_router
from app.routers.documents import router as documents_router
from app.routers.actions import router as actions_router


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Create database tables when PostgreSQL is configured and available."""
    try:
        create_database_tables()
    except (RuntimeError, SQLAlchemyError) as exc:
        print(f"Warning: database initialization skipped: {exc}")
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check() -> dict:
    """Return a simple response confirming that the API is running."""
    return {"status": "healthy", "project": "HireFlow AI"}


@app.get("/db/health")
async def database_health(db: Session = Depends(get_db)) -> dict:
    """Verify that FastAPI can execute a query against PostgreSQL."""
    try:
        db.execute(text("SELECT 1"))
        return {"database": "connected", "status": "healthy"}
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        ) from exc

app.include_router(jobs_router)
app.include_router(candidates_router)
app.include_router(chat_router)
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(actions_router)
