from typing import Any

from pydantic import BaseModel


class Detection(BaseModel):
    code: str | None
    label: str
    name: str | None = None
    speed_limit: int | None = None
    ocr_error: str | None = None
    ocr_text: str | None = None
    ocr_candidates: list[int] = []
    ocr_visual_candidate: int | None = None
    ocr_visual_debug: dict[str, Any] = {}
    confidence: float
    bbox: list[float]
    meaning: str | None = None
    action_required: str | None = None
    category: str | None = None
    legal_reference: str | None = None
    raw: dict[str, Any] = {}


class DetectResponse(BaseModel):
    count: int
    detections: list[Detection]
    annotated_image: str | None = None


class ChatResponse(BaseModel):
    answer: str
    signs: list[dict[str, Any]]
    chat_id: int | None = None
    detections: list[dict[str, Any]] = []
    annotated_image: str | None = None
    rag_sources: list[dict[str, Any]] = []
    answer_source: str | None = None
    llm_error: str | None = None


class AnalyzeImageResponse(BaseModel):
    count: int
    detections: list[Detection]
    answer: str
    annotated_image: str | None = None
    chat_id: int | None = None
    rag_sources: list[dict[str, Any]] = []
    answer_source: str | None = None
    llm_error: str | None = None


class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str | None = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ChatSessionResponse(BaseModel):
    id: int
    title: str
    created_at: Any
    updated_at: Any

    model_config = {"from_attributes": True}


class ChatMessageResponse(BaseModel):
    id: int
    chat_id: int
    role: str
    content: str
    detected_signs: list[str] = []
    detections: list[dict[str, Any]] = []
    image_url: str | None = None
    annotated_image_url: str | None = None
    created_at: Any


class ChatDetailResponse(BaseModel):
    chat: ChatSessionResponse
    messages: list[ChatMessageResponse]
