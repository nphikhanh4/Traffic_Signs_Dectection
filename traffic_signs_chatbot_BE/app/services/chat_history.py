import json
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import ChatMessage, ChatSession, User, utc_now


def create_chat(db: Session, user: User, title: str | None = None) -> ChatSession:
    chat = ChatSession(user_id=user.id, title=title or "Đoạn chat mới")
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def get_user_chat(db: Session, user: User, chat_id: int) -> ChatSession:
    chat = db.query(ChatSession).filter(ChatSession.id == chat_id, ChatSession.user_id == user.id).first()
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy đoạn chat.")
    return chat


def list_chats(db: Session, user: User) -> list[ChatSession]:
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )


def delete_chat(db: Session, user: User, chat_id: int) -> None:
    chat = get_user_chat(db, user, chat_id)
    db.delete(chat)
    db.commit()


def add_message(
    db: Session,
    chat: ChatSession,
    role: str,
    content: str,
    detected_signs: list[str] | None = None,
    detections: list[dict[str, Any]] | None = None,
    image_url: str | None = None,
    annotated_image_url: str | None = None,
) -> ChatMessage:
    message = ChatMessage(
        chat_id=chat.id,
        role=role,
        content=content,
        detected_signs_json=json.dumps(detected_signs, ensure_ascii=False) if detected_signs is not None else None,
        detections_json=json.dumps(detections, ensure_ascii=False) if detections is not None else None,
        image_url=image_url,
        annotated_image_url=annotated_image_url,
    )
    chat.updated_at = utc_now()
    db.add(message)
    db.add(chat)
    db.commit()
    db.refresh(message)
    return message


def message_to_dict(message: ChatMessage) -> dict[str, Any]:
    return {
        "id": message.id,
        "chat_id": message.chat_id,
        "role": message.role,
        "content": message.content,
        "detected_signs": json.loads(message.detected_signs_json) if message.detected_signs_json else [],
        "detections": json.loads(message.detections_json) if message.detections_json else [],
        "image_url": message.image_url,
        "annotated_image_url": message.annotated_image_url,
        "created_at": message.created_at,
    }


def get_latest_detected_signs(chat: ChatSession) -> list[str]:
    for message in reversed(chat.messages):
        if message.detected_signs_json:
            detected_signs = json.loads(message.detected_signs_json)
            if detected_signs:
                return detected_signs
    return []


def get_latest_detections(chat: ChatSession) -> list[dict[str, Any]]:
    for message in reversed(chat.messages):
        if message.detections_json:
            detections = json.loads(message.detections_json)
            if detections:
                return detections
    return []


def get_latest_annotated_image_url(chat: ChatSession) -> str | None:
    for message in reversed(chat.messages):
        if message.annotated_image_url:
            return message.annotated_image_url
    return None
