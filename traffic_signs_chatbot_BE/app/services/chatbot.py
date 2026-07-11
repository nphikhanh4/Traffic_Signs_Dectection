import re
import unicodedata
from typing import Any

from app.services.knowledge_base import KnowledgeBase
from app.services.llm import LLMService
from app.services.penalty import PenaltyService
from app.services.rag import KnowledgeBaseRetriever
from app.services.sign_reasoner import SignReasoner

PENALTY_TERMS = [
    "phạt", "phat", "xử phạt", "xu phat", "mức phạt", "muc phat",
    "tiền phạt", "tien phat", "bị phạt", "bi phat", "trừ điểm", "tru diem",
    "bao nhiêu tiền", "bao nhieu tien", "phạt bao nhiêu", "phat bao nhieu",
    "vi phạm", "vi pham", "bằng lái", "bang lai", "giấy phép lái", "giay phep lai",
]


def is_penalty_question(message: str | None) -> bool:
    if not message:
        return False
    normalized = unicodedata.normalize("NFC", message).lower()
    return any(term in normalized for term in PENALTY_TERMS)


class TrafficSignChatbot:
    def __init__(
        self,
        knowledge_base: KnowledgeBase,
        reasoner: SignReasoner,
        retriever: KnowledgeBaseRetriever,
        llm: LLMService,
        penalty_service: PenaltyService,
        rag_top_k: int,
    ) -> None:
        self.knowledge_base = knowledge_base
        self.reasoner = reasoner
        self.retriever = retriever
        self.llm = llm
        self.penalty_service = penalty_service
        self.rag_top_k = rag_top_k

    def answer(
        self,
        message: str,
        detected_signs: list[str],
        sign_context: list[dict[str, Any]] | None = None,
    ) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]], str, str | None]:
        text_signs = self.knowledge_base.find_signs_in_text(message)
        if text_signs:
            signs = text_signs
        elif sign_context is not None:
            signs = sign_context
        else:
            signs = self.knowledge_base.list_signs(detected_signs)

        rag_sources = self.retriever.search(message, detected_signs=signs, top_k=self.rag_top_k)
        rag_context = self.retriever.format_context(rag_sources)

        penalty_context = ""
        if is_penalty_question(message):
            sign_codes = [s.get("code") for s in signs if s.get("code")]
            speed_over = self._calc_speed_over(signs, message)
            penalty_context = self.penalty_service.format_penalty_context(sign_codes, speed_over=speed_over)

        fallback_answer = self.reasoner.summarize(signs, message=message)
        answer = self.llm.answer(
            message=message,
            detected_signs=signs,
            rag_context=rag_context,
            fallback_answer=fallback_answer,
            penalty_context=penalty_context,
        )
        return answer, signs, rag_sources, self.llm.last_source, self.llm.last_error

    @staticmethod
    def _calc_speed_over(signs: list[dict[str, Any]], message: str | None) -> int | None:
        speed_limit = None
        for s in signs:
            if s.get("code") == "P.127" and s.get("speed_limit"):
                speed_limit = s["speed_limit"]
                break
        if not message:
            return None
        speeds = [int(v) for v in re.findall(r"(\d{2,3})\s*(?:km/?h?)?", message.lower()) if 10 <= int(v) <= 200]
        current_speed = None
        for sp in speeds:
            if speed_limit is None or sp != speed_limit:
                current_speed = sp
                break
        if speed_limit and current_speed and current_speed > speed_limit:
            return current_speed - speed_limit
        return None
