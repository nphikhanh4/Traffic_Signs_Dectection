import json
import re
import unicodedata
from pathlib import Path
from typing import Any


class KnowledgeBase:
    def __init__(self, path: Path, label_map_path: Path | None = None) -> None:
        self.path = path
        self.label_map_path = label_map_path
        self.metadata: dict[str, Any] = {}
        self.categories: dict[str, dict[str, Any]] = {}
        self.signs_by_code: dict[str, dict[str, Any]] = {}
        self.label_map: dict[str, str] = {}
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            raise FileNotFoundError(f"Knowledge base not found: {self.path}")

        with self.path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        self.metadata = data.get("metadata", {})
        self.categories = {
            item["id"]: item for item in data.get("sign_categories", []) if "id" in item
        }
        self.signs_by_code = {
            item["code"]: item for item in data.get("signs", []) if "code" in item
        }

        if self.label_map_path and self.label_map_path.exists():
            with self.label_map_path.open("r", encoding="utf-8") as file:
                self.label_map = json.load(file)

    def resolve_code(self, model_label: str) -> str | None:
        label = str(model_label).strip()
        if label in self.signs_by_code:
            return label
        if label in self.label_map:
            return self.label_map[label]

        normalized = label.lower().replace("_", "").replace("-", "").replace(" ", "")
        for code in self.signs_by_code:
            if code.lower().replace(".", "") == normalized:
                return code

        base_group_code = self._resolve_base_or_group_code(label)
        if base_group_code:
            return base_group_code

        grouped_code = self._resolve_grouped_code(label)
        if grouped_code:
            return grouped_code

        base_code = self._resolve_base_code(label)
        if base_code:
            return base_code
        speed_limit_code = self._resolve_speed_limit_code(label)
        if speed_limit_code:
            return speed_limit_code
        return None

    def _resolve_base_or_group_code(self, label: str) -> str | None:
        match = re.fullmatch(r"([A-Z]+)[.-]?(\d{2,3})", label.strip(), flags=re.IGNORECASE)
        if not match:
            return None

        prefix, number = match.groups()
        base_code = f"{prefix.upper()}.{number}"
        if base_code in self.signs_by_code:
            return base_code

        grouped_pattern = re.compile(
            rf"^{re.escape(prefix.upper())}\.{re.escape(number)}\([^)]+\)$",
            flags=re.IGNORECASE,
        )
        for code in self.signs_by_code:
            if grouped_pattern.fullmatch(code):
                return code

        suffixed_pattern = re.compile(
            rf"^{re.escape(prefix.upper())}\.{re.escape(number)}[a-z]$",
            flags=re.IGNORECASE,
        )
        for code in self.signs_by_code:
            if suffixed_pattern.fullmatch(code):
                return code
        return None

    def _resolve_grouped_code(self, label: str) -> str | None:
        match = re.fullmatch(r"([A-Z]+)\.(\d+)([a-z])", label.strip(), flags=re.IGNORECASE)
        if not match:
            return None

        prefix, number, suffix = match.groups()
        prefix = prefix.upper()
        suffix = suffix.lower()

        for code in self.signs_by_code:
            group_match = re.fullmatch(
                rf"{re.escape(prefix)}\.{re.escape(number)}\(([^)]+)\)",
                code,
                flags=re.IGNORECASE,
            )
            if not group_match:
                continue

            group = group_match.group(1).lower().replace(" ", "")
            if self._suffix_in_group(suffix, group):
                return code
        return None

    def _resolve_base_code(self, label: str) -> str | None:
        match = re.fullmatch(r"([A-Z]+)[.-](\d+)([a-z])", label.strip(), flags=re.IGNORECASE)
        if not match:
            return None

        prefix, number, _suffix = match.groups()
        base_code = f"{prefix.upper()}.{number}"
        if base_code in self.signs_by_code:
            return base_code
        return None

    def _resolve_speed_limit_code(self, label: str) -> str | None:
        normalized = label.strip()
        match = re.search(r"\bP[.-]?127(?:\D|$)", normalized, flags=re.IGNORECASE)
        if match and "P.127" in self.signs_by_code:
            return "P.127"

        lower_label = normalized.lower()
        has_speed_word = any(term in lower_label for term in ["speed", "toc", "tốc"])
        has_speed_number = any(10 <= int(value) <= 120 for value in re.findall(r"\d{2,3}", lower_label))
        if has_speed_word and has_speed_number and "P.127" in self.signs_by_code:
            return "P.127"
        return None

    @staticmethod
    def _suffix_in_group(suffix: str, group: str) -> bool:
        for part in group.split(","):
            if "-" in part:
                start, end = part.split("-", 1)
                if len(start) == 1 and len(end) == 1 and start <= suffix <= end:
                    return True
            elif part == suffix:
                return True
        return False

    def get_sign(self, code: str | None) -> dict[str, Any] | None:
        if not code:
            return None
        return self.signs_by_code.get(code)

    def enrich_detection(self, detection: dict[str, Any]) -> dict[str, Any]:
        code = self.resolve_code(detection["label"])
        sign = self.get_sign(code)
        category = self.categories.get(sign.get("category")) if sign else None
        speed_limit = self._extract_speed_limit(detection.get("label"), code)

        enriched = {
            **detection,
            "code": code,
            "name": sign.get("name") if sign else None,
            "speed_limit": speed_limit,
            "meaning": sign.get("meaning") if sign else None,
            "action_required": sign.get("action_required") if sign else None,
            "category": category.get("name") if category else None,
            "legal_reference": sign.get("legal_reference") if sign else None,
            "raw": {
                "sign": sign,
                "category": category,
            },
        }
        return enriched

    def list_signs(self, codes: list[str]) -> list[dict[str, Any]]:
        signs: list[dict[str, Any]] = []
        for code in codes:
            resolved = self.resolve_code(code) or code
            sign = self.get_sign(resolved)
            if sign:
                category = self.categories.get(sign.get("category"))
                signs.append({**sign, "category_name": category.get("name") if category else None})
        return signs

    def find_signs_in_text(self, text: str, limit: int = 5) -> list[dict[str, Any]]:
        normalized_text = self._normalize_text(text)
        if not normalized_text:
            return []

        matches: dict[str, tuple[int, dict[str, Any]]] = {}

        for raw_code in re.findall(r"\b[A-Z]{1,3}[.-]?\d{2,3}[a-z]?\b", text, flags=re.IGNORECASE):
            resolved = self.resolve_code(raw_code)
            sign = self.get_sign(resolved)
            if sign and resolved:
                matches[resolved] = (0, sign)

        for code, sign in self.signs_by_code.items():
            normalized_code = self._normalize_code(code)
            normalized_name = self._normalize_text(str(sign.get("name", "")))
            if normalized_code and re.search(rf"\b{re.escape(normalized_code)}\b", normalized_text):
                matches.setdefault(code, (0, sign))
                continue

            if not normalized_name or len(normalized_name) < 5:
                continue

            if re.search(rf"\b{re.escape(normalized_name)}\b", normalized_text):
                matches.setdefault(code, (1, sign))

        ordered = sorted(matches.items(), key=lambda item: (item[1][0], len(str(item[1][1].get("name", "")))))
        signs: list[dict[str, Any]] = []
        for code, (_rank, sign) in ordered[:limit]:
            category = self.categories.get(sign.get("category"))
            signs.append(
                {
                    **sign,
                    "category_name": category.get("name") if category else None,
                    "text_match": True,
                    "text_match_code": code,
                }
            )
        return signs

    def list_signs_from_detections(self, detections: list[dict[str, Any]]) -> list[dict[str, Any]]:
        signs: list[dict[str, Any]] = []
        for detection in detections:
            label = detection.get("label") or detection.get("code")
            resolved = self.resolve_code(str(label)) or detection.get("code")
            sign = self.get_sign(resolved)
            if not sign:
                continue
            category = self.categories.get(sign.get("category"))
            signs.append(
                {
                    **sign,
                    "category_name": category.get("name") if category else None,
                    "detection_label": detection.get("label"),
                    "detection_confidence": detection.get("confidence"),
                    "speed_limit": detection.get("speed_limit") or self._extract_speed_limit(label, resolved),
                    "bbox": detection.get("bbox"),
                }
            )
        return signs

    @staticmethod
    def _extract_speed_limit(label: Any, code: str | None) -> int | None:
        if code != "P.127":
            return None

        label_text = str(label or "")
        for value in re.findall(r"\d{2,3}", label_text):
            speed = int(value)
            if speed == 127:
                continue
            if 10 <= speed <= 120:
                return speed
        return None

    @staticmethod
    def _normalize_text(value: str | None) -> str:
        if not value:
            return ""
        decomposed = unicodedata.normalize("NFD", value)
        without_accents = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
        lowered = without_accents.lower()
        return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.]+", " ", lowered)).strip()

    @staticmethod
    def _normalize_code(value: str | None) -> str:
        if not value:
            return ""
        return value.lower().replace("-", ".").strip()
