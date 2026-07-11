from typing import Any

from app.config import Settings


class LLMService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = None
        self.last_error: str | None = None
        self.last_source: str = "disabled"
        self.provider = settings.llm_provider

        from openai import OpenAI

        groq_api_key = self._clean_api_key(settings.groq_api_key)
        openai_api_key = self._clean_api_key(settings.openai_api_key)

        if self.provider == "groq" and groq_api_key:
            self.client = OpenAI(
                api_key=groq_api_key,
                base_url="https://api.groq.com/openai/v1",
            )
        elif self.provider == "openai" and openai_api_key:
            self.client = OpenAI(api_key=openai_api_key)

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def answer(
        self,
        message: str,
        detected_signs: list[dict[str, Any]],
        rag_context: str,
        fallback_answer: str,
        penalty_context: str = "",
    ) -> str:
        self.last_error = None
        if not self.client:
            self.last_source = f"fallback_no_{self.provider}_api_key"
            return fallback_answer

        detected_summary = self._format_detected_signs(detected_signs)
        has_penalty = bool(penalty_context)

        penalty_rule = ""
        penalty_format = ""
        penalty_section = ""
        if has_penalty:
            penalty_rule = (
                "6. Nếu PENALTY_INFO có dữ liệu, đưa mức phạt vào phần \"Mức phạt\". "
                "Chỉ dùng dữ liệu từ PENALTY_INFO, không tự suy đoán mức phạt.\n"
                "7. Với câu hỏi \"có bị phạt không\", Kết luận phải trả lời có/không trước rồi mới nêu mức phạt.\n"
            )
            penalty_format = "Mức phạt: <nêu mức phạt theo loại xe từ PENALTY_INFO, kèm trừ điểm GPLX nếu có>\n"
            penalty_section = f"\nPENALTY_INFO:\n{penalty_context}"

        prompt = f"""Trợ lý giao thông đường bộ Việt Nam. Trả lời trực tiếp, ngắn gọn, không chào xã giao.

QUY TẮC:
1. Nếu câu hỏi KHÔNG liên quan đến biển báo giao thông, luật giao thông đường bộ, hoặc xử phạt vi phạm giao thông → từ chối lịch sự: "Tôi chỉ hỗ trợ các câu hỏi về biển báo và luật giao thông đường bộ Việt Nam."
2. Chỉ dùng biển báo có trong DETECTED_SIGNS hoặc RULE_BASED_GUIDANCE. Không thêm biển mới.
3. Với P.127: chỉ nêu km/h khi speed_limit là số. Nếu UNKNOWN thì nói rõ chưa đọc được.
4. Dùng RULE_BASED_GUIDANCE để tránh kết luận sai. Diễn đạt lại, không lặp nguyên văn.
5. Ưu tiên gọi biển bằng TÊN (ví dụ "Cấm đi ngược chiều"), mã biển chỉ đưa ở Căn cứ.
{penalty_rule}
FORMAT:
Kết luận: <trả lời câu hỏi của người dùng từ 1-2 câu, dùng tên biển>
Cần làm:
- <hành động cụ thể>
Căn cứ:
- <mã biển> - <tên biển>: <ý nghĩa ngắn>
{penalty_format}USER_QUESTION:
{message}

DETECTED_SIGNS:
{detected_summary}

CONTEXT:
{rag_context}

RULE_BASED_GUIDANCE:
{fallback_answer}{penalty_section}""".strip()

        try:
            response = self.client.chat.completions.create(
                model=self.settings.llm_model,
                temperature=0.1,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Trợ lý giao thông Việt Nam. Trả lời dựa trên dữ liệu được cung cấp. "
                            "Không tự tạo luật, không thêm biển báo hoặc mức phạt ngoài dữ liệu."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
            )
            content = response.choices[0].message.content
            self.last_source = f"llm_{self.provider}"
            return content.strip() if content else fallback_answer
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            self.last_source = "fallback_llm_error"
            print(f"[LLMService] Falling back to rule-based answer. {self.last_error}")
            return fallback_answer

    @staticmethod
    def _format_detected_signs(signs: list[dict[str, Any]]) -> str:
        if not signs:
            return "Không có biển báo nào được nhận diện hoặc người dùng chỉ hỏi bằng văn bản."
        lines = []
        for sign in signs:
            speed_limit = sign.get("speed_limit")
            speed_text = f"speed_limit={speed_limit} km/h" if speed_limit else "speed_limit=UNKNOWN"
            lines.append(
                f"- {sign.get('code')} - {sign.get('name')} ({speed_text}): {sign.get('action_required') or sign.get('meaning')}"
            )
        return "\n".join(lines)

    @staticmethod
    def _clean_api_key(api_key: str | None) -> str | None:
        if not api_key:
            return None
        api_key = api_key.strip()
        if not api_key or api_key.startswith("your_"):
            return None
        return api_key
