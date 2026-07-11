from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Settings(BaseModel):
    app_name: str = "Traffic Signs Chatbot Backend"
    app_version: str = "0.1.0"
    root_dir: Path = Path(__file__).resolve().parents[1]
    model_path: Path = root_dir / "models" / "best.pt"
    knowledge_base_path: Path = root_dir / "data" / "traffic_signs_knowledge_base_revised.json"
    label_map_path: Path = root_dir / "data" / "label_map.json"
    penalties_path: Path = root_dir / "data" / "penalties.json"
    database_url: str = f"sqlite:///{root_dir / 'data' / 'traffic_signs_chatbot.db'}"
    llm_provider: str = os.getenv("LLM_PROVIDER", "groq").lower()
    groq_api_key: str | None = os.getenv("GROQ_API_KEY")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")
    llm_model: str = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "5"))
    confidence_threshold: float = float(os.getenv("YOLO_CONFIDENCE_THRESHOLD", "0.55"))
    iou_threshold: float = float(os.getenv("YOLO_IOU_THRESHOLD", "0.6"))
    max_detections: int = int(os.getenv("YOLO_MAX_DETECTIONS", "50"))
    image_size: int = int(os.getenv("YOLO_IMAGE_SIZE", "640"))
    yolo_augment: bool = os.getenv("YOLO_AUGMENT", "false").lower() == "true"
    yolo_agnostic_nms: bool = os.getenv("YOLO_AGNOSTIC_NMS", "false").lower() == "true"
    yolo_save: bool = os.getenv("YOLO_SAVE", "false").lower() == "true"
    yolo_save_txt: bool = os.getenv("YOLO_SAVE_TXT", "false").lower() == "true"
    yolo_project_dir: Path = root_dir / "runs" / "detect"
    yolo_run_name: str = "api"
    speed_ocr_enabled: bool = os.getenv("SPEED_OCR_ENABLED", "true").lower() == "true"
    tesseract_cmd: str | None = os.getenv("TESSERACT_CMD")


@lru_cache
def get_settings() -> Settings:
    return Settings()
