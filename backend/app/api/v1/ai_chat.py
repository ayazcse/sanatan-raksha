import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user_optional
from app.models.ai import AIConversation, AIMessage
from app.models.user import User
from app.schemas.ai import (
    ConversationCreate,
    ConversationHistoryOut,
    ConversationOut,
    MessageIn,
    MessageOut,
)
from app.services.ai.chat_service import AIRateLimitError, AIUnavailableError, send_message

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get("/status")
def ai_status():
    """
    Unauthenticated, cheap status check the frontend uses to decide whether
    to show the chat composer or a clear "not configured" notice — per the
    spec's requirement to never silently fake an AI response when no
    provider is configured.
    """
    settings = get_settings()
    return {
        "configured": settings.is_ai_configured,
        "provider": settings.ai_provider if settings.is_ai_configured else None,
    }


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    conversation = AIConversation(
        user_id=current_user.id if current_user else None,
        title=payload.title,
        language=payload.language,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("/conversations/{conversation_id}", response_model=ConversationHistoryOut)
def get_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    conversation = db.get(AIConversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    if conversation.user_id is not None:
        if current_user is None or current_user.id != conversation.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised")

    messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conversation.id)
        .order_by(AIMessage.created_at.asc())
        .all()
    )
    return ConversationHistoryOut(
        conversation=ConversationOut.model_validate(conversation),
        messages=[
            MessageOut(
                id=str(m.id),
                role=m.role,
                content=m.content,
                citations=json.loads(m.citations_json) if m.citations_json else [],
                model_provider=m.model_provider,
                model_name=m.model_name,
            )
            for m in messages
        ],
    )


@router.post("/conversations/{conversation_id}/messages", response_model=MessageOut)
def post_message(
    conversation_id: uuid.UUID,
    payload: MessageIn,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    conversation = db.get(AIConversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    if conversation.user_id is not None:
        if current_user is None or current_user.id != conversation.user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised")

    rate_limit_key = str(current_user.id) if current_user else f"anon:{conversation_id}"

    try:
        result = send_message(
            db, conversation=conversation, user_message=payload.content, rate_limit_key=rate_limit_key
        )
    except AIUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except AIRateLimitError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc

    return MessageOut(
        id=result.message_id,
        role="assistant",
        content=result.reply,
        citations=result.citations,
        model_provider=result.model_provider,
        model_name=result.model_name,
    )
