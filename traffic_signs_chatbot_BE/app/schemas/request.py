from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    detected_signs: list[str] = Field(default_factory=list)
    chat_id: int | None = None


class AnalyzeTextRequest(BaseModel):
    message: str = Field(default="Hãy phân tích các biển báo trong ảnh.")
    detected_signs: list[str] = Field(default_factory=list)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=80)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str | None = Field(default=None, max_length=120)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class CreateChatRequest(BaseModel):
    title: str | None = Field(default=None, max_length=160)

