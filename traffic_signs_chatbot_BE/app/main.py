from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, init_db
from app.models import User
from app.schemas.request import ChatRequest, CreateChatRequest, LoginRequest, RegisterRequest
from app.schemas.response import (
    AnalyzeImageResponse,
    ChatDetailResponse,
    ChatResponse,
    ChatSessionResponse,
    DetectResponse,
    TokenResponse,
    UserResponse,
)
from app.services.auth import authenticate_user, create_token, get_current_user, hash_password
from app.services.chatbot import TrafficSignChatbot
from app.services.detector import TrafficSignDetector
from app.services.chat_history import (
    add_message,
    create_chat,
    delete_chat,
    get_latest_detected_signs,
    get_latest_detections,
    get_user_chat,
    list_chats,
    message_to_dict,
)
from app.services.knowledge_base import KnowledgeBase
from app.services.llm import LLMService
from app.services.rag import KnowledgeBaseRetriever
from app.services.chatbot import is_penalty_question
from app.services.penalty import PenaltyService
from app.services.sign_reasoner import SignReasoner
from app.services.speed_ocr import SpeedLimitOCR, normalize_tesseract_cmd
from app.utils.annotate import build_annotated_image_data_url, build_image_data_url
from app.utils.image import read_image_from_bytes

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    knowledge_base = KnowledgeBase(settings.knowledge_base_path, settings.label_map_path)
    detector = TrafficSignDetector(
        model_path=settings.model_path,
        confidence_threshold=settings.confidence_threshold,
        iou_threshold=settings.iou_threshold,
        max_detections=settings.max_detections,
        image_size=settings.image_size,
        augment=settings.yolo_augment,
        agnostic_nms=settings.yolo_agnostic_nms,
        save=settings.yolo_save,
        save_txt=settings.yolo_save_txt,
        project_dir=settings.yolo_project_dir,
        run_name=settings.yolo_run_name,
    )
    penalty = PenaltyService(settings.penalties_path)
    reasoner = SignReasoner(penalty_service=penalty)
    retriever = KnowledgeBaseRetriever(knowledge_base)
    llm = LLMService(settings)
    speed_ocr = SpeedLimitOCR(
        enabled=settings.speed_ocr_enabled,
        tesseract_cmd=normalize_tesseract_cmd(settings.tesseract_cmd),
    )

    app.state.knowledge_base = knowledge_base
    app.state.detector = detector
    app.state.speed_ocr = speed_ocr
    app.state.penalty = penalty
    app.state.reasoner = reasoner
    app.state.retriever = retriever
    app.state.llm = llm
    app.state.chatbot = TrafficSignChatbot(
        knowledge_base=knowledge_base,
        reasoner=reasoner,
        retriever=retriever,
        llm=llm,
        penalty_service=penalty,
        rag_top_k=settings.rag_top_k,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _calc_speed_over(signs: list[dict], message: str | None) -> int | None:
    import re
    speed_limit = None
    current_speed = None
    for s in signs:
        if s.get("code") == "P.127" and s.get("speed_limit"):
            speed_limit = s["speed_limit"]
            break
    if message:
        speeds = [int(v) for v in re.findall(r"(\d{2,3})\s*(?:km/?h?)?", message.lower()) if 10 <= int(v) <= 200]
        for sp in speeds:
            if speed_limit is None or sp != speed_limit:
                current_speed = sp
                break
    if speed_limit and current_speed and current_speed > speed_limit:
        return current_speed - speed_limit
    return None


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/ocr/status")
def ocr_status() -> dict[str, object]:
    return app.state.speed_ocr.status()


@app.post("/api/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    existed = db.query(User).filter(User.username == payload.username).first()
    if existed:
        raise HTTPException(status_code=400, detail="Tên đăng nhập đã tồn tại.")

    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(db, user)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = authenticate_user(db, payload.username, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Sai tên đăng nhập hoặc mật khẩu.")

    token = create_token(db, user)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@app.get("/api/auth/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@app.post("/api/chats", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
def create_new_chat(
    payload: CreateChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatSessionResponse:
    chat_session = create_chat(db, current_user, payload.title)
    return ChatSessionResponse.model_validate(chat_session)


@app.get("/api/chats", response_model=list[ChatSessionResponse])
def get_chats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ChatSessionResponse]:
    return [ChatSessionResponse.model_validate(chat) for chat in list_chats(db, current_user)]


@app.get("/api/chats/{chat_id}", response_model=ChatDetailResponse)
def get_chat_detail(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatDetailResponse:
    chat_session = get_user_chat(db, current_user, chat_id)
    return ChatDetailResponse(
        chat=ChatSessionResponse.model_validate(chat_session),
        messages=[message_to_dict(message) for message in chat_session.messages],
    )


@app.delete("/api/chats/{chat_id}")
def delete_chat_session(
    chat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    delete_chat(db, current_user, chat_id)
    return {"deleted": True}


@app.post("/api/detect", response_model=DetectResponse)
async def detect(file: UploadFile = File(...)) -> DetectResponse:
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File upload phải là ảnh.")

    content = await file.read()
    image = read_image_from_bytes(content)

    try:
        detections = app.state.detector.detect(image)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Không thể load hoặc chạy model YOLO: {exc}",
        ) from exc
    enriched = [app.state.knowledge_base.enrich_detection(item) for item in detections]
    enriched = app.state.speed_ocr.enrich_detections(image, enriched)
    annotated_image = build_annotated_image_data_url(image, enriched)
    return DetectResponse(count=len(enriched), detections=enriched, annotated_image=annotated_image)


@app.post("/api/analyze-image", response_model=AnalyzeImageResponse)
async def analyze_image(
    file: UploadFile = File(...),
    message: str = Form(default="Phân tích ảnh biển báo và hướng dẫn người tham gia giao thông."),
    chat_id: int | None = Form(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AnalyzeImageResponse:
    user_message = message.strip() or "Phân tích ảnh biển báo và hướng dẫn người tham gia giao thông."
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File upload phải là ảnh.")

    content = await file.read()
    image = read_image_from_bytes(content)
    try:
        detections = app.state.detector.detect(image)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Không thể load hoặc chạy model YOLO: {exc}",
        ) from exc

    enriched = [app.state.knowledge_base.enrich_detection(item) for item in detections]
    enriched = app.state.speed_ocr.enrich_detections(image, enriched)
    annotated_image = build_annotated_image_data_url(image, enriched)
    original_image = build_image_data_url(image)
    detect_response = DetectResponse(count=len(enriched), detections=enriched, annotated_image=annotated_image)
    signs = []
    for item in detect_response.detections:
        if item.raw and item.raw.get("sign"):
            sign = {
                **item.raw["sign"],
                "category_name": item.category,
                "detection_label": item.label,
                "detection_confidence": item.confidence,
                "speed_limit": item.speed_limit,
                "bbox": item.bbox,
            }
            signs.append(sign)
    rag_sources = app.state.retriever.search(
        user_message,
        detected_signs=signs,
        top_k=settings.rag_top_k,
    )
    rag_context = app.state.retriever.format_context(rag_sources)
    penalty_context = ""
    if is_penalty_question(user_message):
        sign_codes = [s.get("code") for s in signs if s.get("code")]
        speed_over = _calc_speed_over(signs, user_message)
        penalty_context = app.state.penalty.format_penalty_context(sign_codes, speed_over=speed_over)
    fallback_answer = app.state.reasoner.summarize(signs, message=user_message)
    answer = app.state.llm.answer(
        message=user_message,
        detected_signs=signs,
        rag_context=rag_context,
        fallback_answer=fallback_answer,
        penalty_context=penalty_context,
    )
    chat_session = get_user_chat(db, current_user, chat_id) if chat_id else create_chat(db, current_user, "Phân tích ảnh biển báo")
    detection_dicts = [item.model_dump() for item in detect_response.detections]
    detected_codes = [item.code for item in detect_response.detections if item.code]
    add_message(
        db,
        chat_session,
        role="user",
        content=user_message if user_message else f"Đã gửi ảnh: {file.filename or 'image'}",
        detected_signs=detected_codes,
        detections=detection_dicts,
        image_url=original_image,
    )
    add_message(
        db,
        chat_session,
        role="assistant",
        content=answer,
        detected_signs=detected_codes,
        detections=detection_dicts,
        annotated_image_url=detect_response.annotated_image,
    )
    return AnalyzeImageResponse(
        count=detect_response.count,
        detections=detect_response.detections,
        answer=answer,
        annotated_image=detect_response.annotated_image,
        chat_id=chat_session.id,
        rag_sources=rag_sources,
        answer_source=app.state.llm.last_source,
        llm_error=app.state.llm.last_error,
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    chat_session = get_user_chat(db, current_user, payload.chat_id) if payload.chat_id else create_chat(db, current_user)
    latest_detections = get_latest_detections(chat_session)
    latest_sign_context = app.state.knowledge_base.list_signs_from_detections(latest_detections)
    detected_signs = payload.detected_signs or get_latest_detected_signs(chat_session)
    sign_context = latest_sign_context if latest_sign_context else None
    answer, signs, rag_sources, answer_source, llm_error = app.state.chatbot.answer(payload.message, detected_signs, sign_context=sign_context)
    response_sign_codes = [str(sign.get("code")) for sign in signs if sign.get("code")]
    add_message(db, chat_session, role="user", content=payload.message, detected_signs=response_sign_codes)
    add_message(
        db,
        chat_session,
        role="assistant",
        content=answer,
        detected_signs=response_sign_codes,
    )
    return ChatResponse(
        answer=answer,
        signs=signs,
        chat_id=chat_session.id,
        detections=[],
        annotated_image=None,
        rag_sources=rag_sources,
        answer_source=answer_source,
        llm_error=llm_error,
    )
