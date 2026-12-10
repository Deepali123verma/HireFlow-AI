from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import SessionLocal, is_database_configured
from app.models.user import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.ai_service import (
    DatabaseUnavailableError,
    GeminiConfigurationError,
    GeminiServiceError,
    generate_chat_response,
)


router = APIRouter(tags=["AI Assistant"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    message = payload.message.strip()
    if not message:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty",
        )

    history = [
        {"role": item.role, "content": item.content.strip()}
        for item in payload.history
        if item.content.strip()
    ]

    db: Session | None = None
    if is_database_configured() and SessionLocal is not None:
        db = SessionLocal()

    try:
        result = generate_chat_response(message, history, db, current_user)
        answer = result["answer"]
        return ChatResponse(
            response=answer,
            answer=answer,
            sources=result.get("sources", []),
            data=result.get("data"),
            document_sources=result.get("document_sources", []),
            pending_action=result.get("pending_action"),
        )
    except DatabaseUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Live database data is unavailable. Configure DATABASE_URL and start PostgreSQL.",
        ) from exc
    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI assistant is not configured",
        ) from exc
    except GeminiServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to get a response from the AI assistant",
        ) from exc
    finally:
        if db is not None:
            db.close()
