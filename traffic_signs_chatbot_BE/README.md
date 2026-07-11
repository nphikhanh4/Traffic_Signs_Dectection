# Traffic Signs Chatbot Backend

Backend FastAPI cho hệ thống nhận diện biển báo giao thông Việt Nam bằng YOLO và trả lời dựa trên knowledge base.

## Cấu trúc

```text
app/
  main.py
  config.py
  services/
    detector.py
    knowledge_base.py
    sign_reasoner.py
    rag.py
    llm.py
    chatbot.py
    auth.py
    chat_history.py
  schemas/
  utils/
data/
  traffic_signs_knowledge_base_revised.json
  traffic_signs_chatbot.db
  label_map.example.json
models/
  best.pt
```

## Cài đặt

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Chạy server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Mở tài liệu API:

```text
http://localhost:8000/docs
```

## API chính

- `POST /api/detect`: upload ảnh, trả danh sách biển báo nhận diện được.
- `POST /api/analyze-image`: upload ảnh, trả detection, câu trả lời RAG/LLM và lưu vào lịch sử chat.
- `POST /api/chat`: gửi câu hỏi và danh sách mã biển báo đã detect, trả câu trả lời RAG/LLM và lưu vào lịch sử chat.

## RAG và LLM

Backend luôn dùng RAG local trên `traffic_signs_knowledge_base_revised.json` để lấy các biển báo liên quan nhất. RAG hiện dùng TF-IDF nội bộ, không cần vector database.

Nếu có `GROQ_API_KEY`, backend sẽ gọi Groq LLM để sinh câu trả lời tự nhiên hơn dựa trên ngữ cảnh RAG. Nếu không có key, backend tự fallback về rule-based answer trong `sign_reasoner.py`.

PowerShell:

```powershell
$env:LLM_PROVIDER="groq"
$env:GROQ_API_KEY="your_groq_api_key"
$env:LLM_MODEL="llama-3.1-8b-instant"
$env:RAG_TOP_K="5"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Response của `/api/chat` và `/api/analyze-image` có thêm `rag_sources` để frontend hiển thị nguồn tri thức đã dùng.

## OCR đọc tốc độ trên biển P.127

Backend có bước OCR optional để đọc số trên biển tốc độ tối đa `P.127`, ví dụ `40`, `50`, `60`. Khi đọc được, response detection sẽ có:

```json
{
  "code": "P.127",
  "speed_limit": 40
}
```

Cài Python package:

```powershell
pip install -r requirements.txt
```

Cài Tesseract OCR cho Windows, sau đó cấu hình `.env`:

```env
SPEED_OCR_ENABLED=true
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

Nếu chưa cài Tesseract hoặc OCR không đọc rõ số, backend vẫn chạy bình thường và `speed_limit` sẽ là `null`.

## Đăng nhập và lịch sử chat

Backend dùng SQLite tại:

```text
data/traffic_signs_chatbot.db
```

Các endpoint cần đăng nhập dùng header:

```text
Authorization: Bearer <access_token>
```

Endpoint auth:

- `POST /api/auth/register`: tạo tài khoản và trả token.
- `POST /api/auth/login`: đăng nhập và trả token.
- `GET /api/auth/me`: lấy thông tin user hiện tại.

Ví dụ register:

```json
{
  "username": "demo",
  "password": "123456",
  "full_name": "Demo User"
}
```

Endpoint chat history:

- `POST /api/chats`: tạo đoạn chat mới.
- `GET /api/chats`: lấy danh sách đoạn chat.
- `GET /api/chats/{chat_id}`: lấy lịch sử message của một đoạn chat.

Ví dụ body cho `/api/chat`:

```json
{
  "message": "Tôi có được đi tiếp không?",
  "detected_signs": ["P.102", "W.201a"],
  "chat_id": 1
}
```

## Mapping class YOLO sang knowledge base

Nếu tên class trong `best.pt` trùng mã biển báo như `P.102`, backend tự tra được KB.

Nếu tên class khác mã KB, tạo file:

```text
data/label_map.json
```

Ví dụ:

```json
{
  "cam_nguoc_chieu": "P.102",
  "cam_o_to": "P.103a"
}
```

Backend cũng tự map các mã biến thể vào mã nhóm trong KB, ví dụ `P.123a` -> `P.123(a,b)`.

Nếu có class detect được nhưng chưa có trong KB, phần `meaning` và `action_required` sẽ rỗng cho đến khi bạn bổ sung vào `traffic_signs_knowledge_base_revised.json` hoặc map sang mã phù hợp trong `data/label_map.json`.
