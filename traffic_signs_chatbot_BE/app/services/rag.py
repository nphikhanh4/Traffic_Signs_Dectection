import math
import re
from collections import Counter
from typing import Any

from app.services.knowledge_base import KnowledgeBase


TOKEN_PATTERN = re.compile(r"[A-Za-zÀ-ỹ0-9.()-]+", flags=re.UNICODE)


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_PATTERN.findall(text)]


class KnowledgeBaseRetriever:
    def __init__(self, knowledge_base: KnowledgeBase) -> None:
        self.knowledge_base = knowledge_base
        self.documents: list[dict[str, Any]] = []
        self.doc_vectors: list[Counter[str]] = []
        self.idf: dict[str, float] = {}
        self._build_index()

    def _build_index(self) -> None:
        docs: list[dict[str, Any]] = []
        vectors: list[Counter[str]] = []
        document_frequency: Counter[str] = Counter()

        for sign in self.knowledge_base.signs_by_code.values():
            category = self.knowledge_base.categories.get(sign.get("category"), {})
            text = self._document_text(sign, category)
            vector = Counter(tokenize(text))
            docs.append({"sign": sign, "category": category, "text": text})
            vectors.append(vector)
            document_frequency.update(vector.keys())

        total_docs = max(len(docs), 1)
        self.idf = {
            term: math.log((1 + total_docs) / (1 + frequency)) + 1
            for term, frequency in document_frequency.items()
        }
        self.documents = docs
        self.doc_vectors = vectors

    def search(
        self,
        query: str,
        detected_signs: list[dict[str, Any]] | None = None,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        query_parts = [query]
        for sign in detected_signs or []:
            query_parts.extend(
                [
                    str(sign.get("code", "")),
                    str(sign.get("name", "")),
                    str(sign.get("meaning", "")),
                    str(sign.get("action_required", "")),
                    str(sign.get("notes", "")),
                ]
            )

        query_vector = Counter(tokenize(" ".join(query_parts)))
        scored: list[tuple[float, dict[str, Any]]] = []
        for doc, doc_vector in zip(self.documents, self.doc_vectors):
            score = self._cosine_similarity(query_vector, doc_vector)
            code = doc["sign"].get("code")
            if any(sign.get("code") == code for sign in detected_signs or []):
                score += 2.0
            if score > 0:
                scored.append((score, doc))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "score": round(score, 4),
                "code": doc["sign"].get("code"),
                "name": doc["sign"].get("name"),
                "category": doc["category"].get("name"),
                "meaning": doc["sign"].get("meaning"),
                "action_required": doc["sign"].get("action_required"),
                "notes": doc["sign"].get("notes"),
                "legal_reference": doc["sign"].get("legal_reference"),
                "sign": doc["sign"],
            }
            for score, doc in scored[:top_k]
        ]

    def format_context(self, results: list[dict[str, Any]]) -> str:
        if not results:
            return "Không tìm thấy ngữ cảnh phù hợp trong knowledge base."

        blocks = []
        for index, item in enumerate(results, start=1):
            blocks.append(
                "\n".join(
                    [
                        f"[{index}] {item.get('code')} - {item.get('name')}",
                        f"Nhóm: {item.get('category')}",
                        f"Ý nghĩa: {item.get('meaning')}",
                        f"Cần làm: {item.get('action_required')}",
                        f"Ghi chú: {item.get('notes') or 'Không có'}",
                        f"Căn cứ: {item.get('legal_reference')}",
                    ]
                )
            )
        return "\n\n".join(blocks)

    def _cosine_similarity(self, query_vector: Counter[str], doc_vector: Counter[str]) -> float:
        if not query_vector or not doc_vector:
            return 0.0

        terms = set(query_vector) | set(doc_vector)
        dot = 0.0
        query_norm = 0.0
        doc_norm = 0.0

        for term in terms:
            weight = self.idf.get(term, 1.0)
            query_value = query_vector.get(term, 0) * weight
            doc_value = doc_vector.get(term, 0) * weight
            dot += query_value * doc_value
            query_norm += query_value * query_value
            doc_norm += doc_value * doc_value

        if query_norm == 0 or doc_norm == 0:
            return 0.0
        return dot / (math.sqrt(query_norm) * math.sqrt(doc_norm))

    @staticmethod
    def _document_text(sign: dict[str, Any], category: dict[str, Any]) -> str:
        values = [
            sign.get("code"),
            sign.get("name"),
            sign.get("meaning"),
            sign.get("action_required"),
            " ".join(sign.get("applies_to", []) or []),
            " ".join(sign.get("exceptions", []) or []),
            sign.get("notes"),
            sign.get("placement"),
            sign.get("legal_reference"),
            category.get("name"),
            category.get("description"),
        ]
        return " ".join(str(value) for value in values if value)
