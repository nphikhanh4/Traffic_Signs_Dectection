# Hướng dẫn cài đặt và chạy dự án Traffic Signs Chatbot

Dự án gồm 2 phần:

- `traffic_signs_chatbot_BE/`: Backend FastAPI (Python) — nhận diện biển báo bằng YOLO, RAG + LLM trả lời.
- `traffic_signs_chatbot_FE/`: Frontend React + Vite (TypeScript).

## Yêu cầu hệ thống

- Python 3.10+ (đã kiểm tra máy hiện tại có Python 3.13.1)
- Node.js 18+ và npm hoặc pnpm (đã kiểm tra máy hiện tại có Node v22.14.0, npm 10.9.2)
- (Tùy chọn) Tesseract OCR nếu muốn đọc số tốc độ trên biển P.127

---

## 1. Cài đặt Backend (BE)

Mở terminal tại thư mục `traffic_signs_chatbot_BE`:

```powershell
cd traffic_signs_chatbot_BE
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Cấu hình biến môi trường

File `.env` đã có sẵn trong thư mục `traffic_signs_chatbot_BE/`. Các biến chính:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=<your_groq_api_key>
LLM_MODEL=llama-3.3-70b-versatile
RAG_TOP_K=5
YOLO_CONFIDENCE_THRESHOLD=0.5
YOLO_IOU_THRESHOLD=0.6
YOLO_MAX_DETECTIONS=20
YOLO_IMAGE_SIZE=960
SPEED_OCR_ENABLED=true
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

> ⚠️ File `.env` hiện tại chứa `GROQ_API_KEY` thật. Vì đây là khóa API, **không commit/chia sẻ file này**. `.env` đã được thêm vào `.gitignore` nên sẽ không bị đẩy lên git, nhưng nếu key đã từng bị lộ (ví dụ dán vào chat, gửi ai đó), nên vào [Groq Console](https://console.groq.com/keys) thu hồi và tạo key mới.

Nếu không có `GROQ_API_KEY`, backend vẫn chạy được nhưng sẽ tự fallback sang trả lời rule-based (không dùng LLM).

Nếu muốn dùng OCR đọc biển tốc độ P.127, cần cài thêm [Tesseract OCR cho Windows](https://github.com/UB-Mannheim/tesseract/wiki) và trỏ đúng đường dẫn `TESSERACT_CMD` trong `.env`.

### Chạy server Backend

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API docs (Swagger): http://localhost:8000/docs
- Các API chính:
  - `POST /api/detect` — upload ảnh, nhận diện biển báo.
  - `POST /api/analyze-image` — upload ảnh, trả detection + câu trả lời RAG/LLM.
  - `POST /api/chat` — gửi câu hỏi + mã biển đã detect, trả câu trả lời.
  - `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` — đăng ký/đăng nhập.
  - `POST /api/chats`, `GET /api/chats`, `GET /api/chats/{chat_id}` — lịch sử chat.

Dữ liệu SQLite lưu tại `data/traffic_signs_chatbot.db`, model YOLO tại `models/best.pt` (đã có sẵn trong repo).

---

## 2. Cài đặt Frontend (FE)

Mở terminal khác tại thư mục `traffic_signs_chatbot_FE`:

```powershell
cd traffic_signs_chatbot_FE
npm install
```

(Dự án có cấu hình `pnpm-workspace.yaml` nên cũng có thể dùng `pnpm install` nếu bạn có pnpm.)

### Cấu hình biến môi trường

File `.env` đã có sẵn, trỏ về backend:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Nếu backend chạy ở host/port khác, sửa lại giá trị này cho khớp.

### Chạy Frontend (chế độ dev)

```powershell
npm run dev
```

Mặc định Vite sẽ chạy tại http://localhost:5173 (xem terminal để biết chính xác cổng nếu bị chiếm dụng).

### Build production

```powershell
npm run build
```

Kết quả build nằm trong thư mục `dist/`.

---

## 3. Chạy toàn bộ hệ thống

1. Terminal 1 — chạy Backend:
   ```powershell
   cd traffic_signs_chatbot_BE
   .venv\Scripts\activate
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
2. Terminal 2 — chạy Frontend:
   ```powershell
   cd traffic_signs_chatbot_FE
   npm run dev
   ```
3. Mở trình duyệt tại địa chỉ Vite in ra (thường là http://localhost:5173).

---

## 4. Xử lý sự cố thường gặp

| Vấn đề | Cách xử lý |
|---|---|
| `ModuleNotFoundError` khi chạy BE | Kiểm tra đã `activate` venv và chạy `pip install -r requirements.txt` chưa. |
| Frontend gọi API lỗi CORS/không kết nối được | Kiểm tra `VITE_API_BASE_URL` trong `traffic_signs_chatbot_FE/.env` có khớp địa chỉ backend đang chạy không. |
| Không có câu trả lời từ LLM, chỉ có câu trả lời rule-based | Kiểm tra `GROQ_API_KEY` trong `traffic_signs_chatbot_BE/.env` có hợp lệ không. |
| `speed_limit` luôn là `null` trên biển P.127 | Cần cài Tesseract OCR và cấu hình đúng `TESSERACT_CMD`. |
| Cổng 8000 hoặc 5173 đã bị chiếm dụng | Đổi `--port` khi chạy uvicorn, hoặc cấu hình `server.port` trong `vite.config.ts`. |
