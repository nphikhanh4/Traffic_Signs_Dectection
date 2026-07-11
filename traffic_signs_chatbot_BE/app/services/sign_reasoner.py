import re as _re_module
import unicodedata
from typing import Any

from app.services.penalty import PenaltyService

PRIORITY = {
    "P": 1,
    "R": 2,
    "W": 3,
    "I": 4,
    "S": 5,
}

class SignReasoner:
    def __init__(self, penalty_service: PenaltyService | None = None) -> None:
        self.penalty_service = penalty_service

    def summarize(self, signs: list[dict[str, Any]], message: str | None = None) -> str:
        if not signs:
            return (
                "Tôi chưa nhận diện được biển báo nào đủ rõ trong ảnh. "
                "Bạn nên chụp lại gần hơn, đủ sáng và để biển báo nằm rõ trong khung hình."
            )

        ordered = sorted(signs, key=lambda sign: self._rank_sign(sign, message))
        direct_answer = self._build_direct_answer(ordered, message)
        lines = []
        if direct_answer:
            lines.append(direct_answer)

        lines.append("Các biển báo làm căn cứ:")

        for index, sign in enumerate(ordered, start=1):
            action = sign.get("action_required") or "Cần quan sát và tuân thủ theo nội dung biển báo."
            confidence = sign.get("detection_confidence")
            confidence_text = f" (độ tin cậy {round(float(confidence) * 100)}%)" if confidence is not None else ""
            lines.append(f"{index}. {sign.get('code')} - {sign.get('name')}{confidence_text}: {action}")

        relevant_speed_sign = self._find_speed_limit_sign(ordered) if self._is_speed_question(message) else None
        movement_answer = self._build_movement_answer(ordered) if self._is_movement_question(message) else None
        strongest = relevant_speed_sign or ordered[0]
        category = strongest.get("category")
        if movement_answer:
            conclusion = movement_answer
        elif relevant_speed_sign:
            speed_limit = relevant_speed_sign.get("speed_limit")
            conclusion = (
                f"Kết luận: ảnh có biển {strongest.get('code')} ({strongest.get('name')}). "
                + (
                    f"Tốc độ tối đa bạn được đi là {speed_limit} km/h."
                    if speed_limit
                    else (
                        "Tốc độ tối đa bạn được đi là trị số km/h ghi trực tiếp trên biển đó. "
                        "Hiện hệ thống mới nhận diện loại biển tốc độ tối đa, chưa đọc được con số trên mặt biển bằng OCR; "
                        "không được lấy tốc độ bạn đang chạy làm giới hạn trên biển."
                    )
                )
            )
        elif strongest.get("code") in {"DP.133", "DP.134", "DP.135"}:
            conclusion = self._build_end_of_prohibition_answer(ordered, message) or (
                f"Kết luận: biển {strongest.get('code')} ({strongest.get('name')}) cho biết lệnh cấm tương ứng trước đó hết hiệu lực."
            )
        elif strongest.get("code") in {"P.130", "P.131a", "P.131b", "P.131c"}:
            conclusion = self._build_parking_restriction_answer([strongest]) or (
                f"Kết luận: cần tuân thủ biển {strongest.get('code')} ({strongest.get('name')})."
            )
        elif self._is_turn_restriction(strongest):
            conclusion = self._build_turn_restriction_answer([strongest]) or (
                f"Kết luận: cần tuân thủ biển {strongest.get('code')} ({strongest.get('name')})."
            )
        elif category == "P":
            conclusion = (
                f"Kết luận: cần ưu tiên tuân thủ biển cấm {strongest.get('code')} "
                f"({strongest.get('name')}). Nếu hướng đi của bạn thuộc phạm vi cấm, không tiếp tục đi vào."
            )
        elif category == "R":
            conclusion = (
                f"Kết luận: cần thực hiện đúng hiệu lệnh của biển {strongest.get('code')} "
                f"({strongest.get('name')})."
            )
        elif category == "W":
            conclusion = (
                f"Kết luận: đây là tình huống cảnh báo. Hãy giảm tốc độ, quan sát kỹ và chuẩn bị xử lý theo "
                f"biển {strongest.get('code')} ({strongest.get('name')})."
            )
        else:
            conclusion = "Kết luận: hãy đọc các biển chỉ dẫn/phụ trong ảnh và đi theo đúng thông tin được cung cấp."

        if not direct_answer:
            lines.append(conclusion)

        from app.services.chatbot import is_penalty_question
        if is_penalty_question(message):
            penalty_text = self._build_penalty_warning(signs, message)
            if penalty_text:
                lines.append(penalty_text)

        if message:
            lines.append(
                "Lưu ý: câu trả lời chỉ dựa trên biển báo nhận diện được trong ảnh và cơ sở tri thức hiện có."
            )

        return "\n".join(lines)

    def _build_direct_answer(self, signs: list[dict[str, Any]], message: str | None) -> str | None:
        vehicle_type = self._detect_vehicle_type(message)
        if vehicle_type:
            straight_answer = self._build_straight_answer(signs, vehicle_type, message)
            if straight_answer:
                return straight_answer
            vehicle_answer = self._build_vehicle_answer(signs, vehicle_type)
            if vehicle_answer:
                return vehicle_answer

        speed_parking_answer = self._build_speed_parking_answer(signs, message)
        if speed_parking_answer:
            return speed_parking_answer

        if self._is_action_question(message):
            parking_answer = self._build_parking_restriction_answer(signs)
            if parking_answer:
                return parking_answer

            turn_answer = self._build_turn_restriction_answer(signs)
            if turn_answer:
                return turn_answer

        if self._is_movement_question(message):
            movement_answer = self._build_movement_answer(signs)
            if movement_answer:
                return movement_answer

        if self._has_end_of_prohibition(signs):
            end_answer = self._build_end_of_prohibition_answer(signs, message)
            if end_answer:
                return end_answer

        if self._is_speed_question(message):
            speed_sign = self._find_speed_limit_sign(signs)
            if speed_sign:
                speed_limit = speed_sign.get("speed_limit")
                current_speed = self._extract_current_speed(message, speed_limit)
                if speed_limit and current_speed:
                    if current_speed > speed_limit:
                        return (
                            f"Trả lời câu hỏi của bạn: bạn đang chạy {current_speed} km/h, trong khi biển {speed_sign.get('code')} "
                            f"quy định tối đa {speed_limit} km/h. Bạn đang vượt quá giới hạn, hãy giảm tốc xuống không quá "
                            f"{speed_limit} km/h trước khi vào phạm vi hiệu lực của biển."
                        )
                    return (
                        f"Trả lời câu hỏi của bạn: biển {speed_sign.get('code')} quy định tối đa {speed_limit} km/h. "
                        f"Bạn đang chạy {current_speed} km/h nên chưa vượt giới hạn này, nhưng vẫn cần giữ tốc độ an toàn theo điều kiện đường."
                    )
                if speed_limit:
                    subject = "câu hỏi đang nhắc đến" if self._has_text_match(signs) else "ảnh có"
                    return (
                        f"Trả lời câu hỏi của bạn: {subject} biển {speed_sign.get('code')} "
                        f"({speed_sign.get('name')}). Tốc độ tối đa được phép là {speed_limit} km/h."
                    )
                subject = "câu hỏi đang nhắc đến" if self._has_text_match(signs) else "ảnh có"
                return (
                    f"Trả lời câu hỏi của bạn: {subject} biển {speed_sign.get('code')} "
                    f"({speed_sign.get('name')}). Bạn không được chạy vượt quá trị số km/h ghi trên biển. "
                    "Hệ thống hiện nhận diện được loại biển tốc độ tối đa, nhưng chưa đọc được con số cụ thể trên mặt biển bằng OCR; "
                    "vì vậy tôi không thể kết luận giới hạn là bao nhiêu km/h nếu chỉ dựa trên kết quả detection hiện tại."
                )

        if self._is_parking_question(message):
            parking_signs = [
                sign
                for sign in signs
                if sign.get("code") in {"P.130", "P.131a", "P.131b", "P.131c"}
            ]
            if parking_signs:
                restrictions = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in parking_signs)
                return f"Trả lời câu hỏi của bạn: trong phạm vi hiệu lực của {restrictions}, bạn không được đỗ xe; nếu có P.130 thì cũng không được dừng xe."

        if self._is_meaning_question(message):
            parking_answer = self._build_parking_restriction_answer(signs)
            if parking_answer:
                return parking_answer
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in signs[:3])
            if self._has_text_match(signs):
                return f"Trả lời câu hỏi của bạn: câu hỏi đang nhắc đến {names}. Nội dung chi tiết của từng biển ở phần căn cứ bên dưới."
            return f"Trả lời câu hỏi của bạn: ảnh có {names}. Nội dung chi tiết của từng biển ở phần căn cứ bên dưới."

        return None

    def _rank_sign(self, sign: dict[str, Any], message: str | None) -> tuple[int, int]:
        if sign.get("code") in {"DP.133", "DP.134", "DP.135"}:
            return (0, 0)
        if self._is_movement_question(message):
            code = sign.get("code")
            if code in {"P.101", "P.102"}:
                return (0, 0)
            if code in {"P.130", "P.131a", "P.131b", "P.131c"}:
                return (2, 0)
            if code == "P.127":
                return (3, 0)
        if self._is_speed_question(message) and sign.get("code") == "P.127":
            return (0, 0)
        return (PRIORITY.get(sign.get("category", ""), 99), 1)

    @staticmethod
    def _is_speed_question(message: str | None) -> bool:
        if not message:
            return False
        normalized = SignReasoner._normalize_message(message)
        speed_terms = ["tốc độ", "toc do", "km/h", "tối đa", "toi da", "bao nhiêu", "bao nhieu"]
        return any(term in normalized for term in speed_terms)

    @staticmethod
    def _is_parking_question(message: str | None) -> bool:
        if not message:
            return False
        normalized = SignReasoner._normalize_message(message)
        parking_terms = ["đỗ", "đậu", "dừng", "do xe", "dau xe", "dung xe", "parking", "park"]
        return any(term in normalized for term in parking_terms)

    @staticmethod
    def _is_meaning_question(message: str | None) -> bool:
        if not message:
            return False
        normalized = SignReasoner._normalize_message(message)
        meaning_terms = ["nghĩa", "nghia", "ý nghĩa", "y nghia", "là gì", "la gi", "biển gì", "bien gi"]
        return any(term in normalized for term in meaning_terms)

    def _detect_vehicle_type(self, message: str | None) -> str | None:
        if not message:
            return None
        normalized = self._normalize_message(message)
        action_terms = self._action_terms()
        if not any(term in normalized for term in action_terms):
            return None

        vehicle_terms = [
            ("motorcycle", ["xe máy", "xe may", "mô tô", "mo to", "motorbike", "motorcycle"]),
            ("car", ["ô tô", "oto", "o to", "xe hơi", "xe hoi", "car"]),
            ("truck", ["xe tải", "xe tai", "truck", "container", "xe chở hàng", "xe cho hang"]),
            ("bus", ["xe khách", "xe khach", "xe buýt", "xe buyt", "bus"]),
            ("bicycle", ["xe đạp", "xe dap", "bicycle", "bike"]),
            ("pedestrian", ["người đi bộ", "nguoi di bo", "đi bộ", "di bo", "pedestrian"]),
        ]
        for vehicle_type, terms in vehicle_terms:
            if any(term in normalized for term in terms):
                return vehicle_type
        return None

    def _is_action_question(self, message: str | None) -> bool:
        if not message:
            return False
        normalized = self._normalize_message(message)
        return any(term in normalized for term in self._action_terms())

    @staticmethod
    def _action_terms() -> list[str]:
        return [
            "nên làm gì",
            "nen lam gi",
            "đi tiếp",
            "di tiep",
            "gặp",
            "gap",
            "xử lý",
            "xu ly",
            "được đi",
            "duoc di",
            "phải đi",
            "phai di",
            "đi thế nào",
            "di the nao",
            "đi như thế nào",
            "di nhu the nao",
            "làm sao",
            "lam sao",
            "đi thẳng",
            "di thang",
            "phải không",
            "phai khong",
            "đúng không",
            "dung khong",
            "được không",
            "duoc khong",
        ]

    @staticmethod
    def _find_speed_limit_sign(signs: list[dict[str, Any]]) -> dict[str, Any] | None:
        for sign in signs:
            if sign.get("code") == "P.127":
                return sign
        return None

    @staticmethod
    def _has_end_of_prohibition(signs: list[dict[str, Any]]) -> bool:
        return any(sign.get("code") in {"DP.133", "DP.134", "DP.135"} for sign in signs)

    def _build_end_of_prohibition_answer(self, signs: list[dict[str, Any]], message: str | None) -> str | None:
        end_sign = next((sign for sign in signs if sign.get("code") in {"DP.133", "DP.134", "DP.135"}), None)
        if not end_sign:
            return None

        previous_speed = self._extract_speed_value(message)
        if end_sign.get("code") == "DP.135":
            if previous_speed:
                return (
                    f"Kết luận: biển {end_sign.get('code')} ({end_sign.get('name')}) báo hết tất cả các lệnh cấm trước đó, "
                    f"nên giới hạn tốc độ tối đa {previous_speed} km/h trước đó hết hiệu lực từ vị trí đặt biển. "
                    "Sau biển này, bạn không được mặc định chạy tùy ý; tốc độ tối đa sẽ theo quy định chung của loại đường/phương tiện "
                    "hoặc theo biển báo mới nếu có."
                )
            return (
                f"Kết luận: biển {end_sign.get('code')} ({end_sign.get('name')}) báo hết tất cả các lệnh cấm trước đó. "
                "Sau biển này, tiếp tục tuân thủ quy định chung trên đoạn đường tiếp theo hoặc biển báo mới nếu có."
            )

        if previous_speed:
            return (
                f"Kết luận: biển {end_sign.get('code')} ({end_sign.get('name')}) cho biết lệnh cấm tương ứng trước đó hết hiệu lực; "
                f"nếu lệnh trước là tốc độ tối đa {previous_speed} km/h thì giới hạn đó không còn áp dụng sau biển này. "
                "Tốc độ sau đó theo quy định chung hoặc biển báo mới."
            )
        return (
            f"Kết luận: biển {end_sign.get('code')} ({end_sign.get('name')}) cho biết lệnh cấm tương ứng trước đó hết hiệu lực."
        )

    @staticmethod
    def _extract_speed_value(message: str | None) -> str | None:
        if not message:
            return None
        import re

        match = re.search(r"(\d{2,3})\s*(?:km/h|kmh|km)?", SignReasoner._normalize_message(message))
        return match.group(1) if match else None

    @staticmethod
    def _is_movement_question(message: str | None) -> bool:
        if not message:
            return False
        normalized = SignReasoner._normalize_message(message)
        movement_terms = [
            "đi tiếp",
            "di tiep",
            "được đi",
            "duoc di",
            "có được đi",
            "co duoc di",
            "đi vào",
            "di vao",
            "tiếp tục",
            "tiep tuc",
        ]
        return any(term in normalized for term in movement_terms)

    def _build_movement_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        no_entry_codes = {"P.101", "P.102"}
        if codes & no_entry_codes:
            blocking_signs = [sign for sign in signs if sign.get("code") in no_entry_codes]
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Kết luận: không được đi tiếp theo hướng có hiệu lực của biển {names}."

        restrictions: list[str] = []
        if any(code in codes for code in {"P.130", "P.131a", "P.131b", "P.131c"}):
            restrictions.append("không được dừng/đỗ xe trong phạm vi hiệu lực của biển cấm dừng hoặc cấm đỗ")
        if "P.127" in codes:
            speed_sign = self._find_speed_limit_sign(signs)
            speed_limit = speed_sign.get("speed_limit") if speed_sign else None
            if speed_limit:
                restrictions.append(f"không vượt quá {speed_limit} km/h theo biển P.127")
            else:
                restrictions.append("không vượt quá tốc độ tối đa ghi trên biển P.127")

        if restrictions:
            return (
                "Kết luận: bạn có thể tiếp tục đi qua khu vực này nếu không có biển cấm đi vào/hướng đi khác, "
                + "; ".join(restrictions)
                + "."
            )
        return None

    def _build_vehicle_answer(self, signs: list[dict[str, Any]], vehicle_type: str) -> str | None:
        if vehicle_type == "motorcycle":
            return self._build_motorcycle_answer(signs)
        if vehicle_type == "car":
            return self._build_car_answer(signs)
        if vehicle_type == "truck":
            return self._build_truck_answer(signs)
        if vehicle_type == "bus":
            return self._build_bus_answer(signs)
        if vehicle_type == "bicycle":
            return self._build_bicycle_answer(signs)
        if vehicle_type == "pedestrian":
            return self._build_pedestrian_answer(signs)
        return None

    def _build_straight_answer(self, signs: list[dict[str, Any]], vehicle_type: str, message: str | None) -> str | None:
        if not self._is_straight_question(message):
            return None

        vehicle_label = self._vehicle_label(vehicle_type)
        codes = {sign.get("code") for sign in signs}
        blocking_codes_by_vehicle = {
            "motorcycle": {"P.101", "P.102", "P.104", "P.111a"},
            "car": {"P.101", "P.102", "P.103a"},
            "truck": {"P.101", "P.102", "P.106a", "P.106b", "P.106c"},
            "bus": {"P.101", "P.102", "P.107"},
            "bicycle": {"P.101", "P.102", "P.110a"},
            "pedestrian": {"P.101", "P.102", "P.112"},
        }
        blocking_codes = blocking_codes_by_vehicle.get(vehicle_type, set())
        blockers = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blockers:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blockers)
            return f"Với {vehicle_label}: không được đi thẳng nếu bạn đi vào hướng/phạm vi có hiệu lực của {names}."

        forbidden_actions: list[str] = []
        if "P.123a" in codes:
            forbidden_actions.append("không rẽ trái")
        if "P.123b" in codes:
            forbidden_actions.append("không rẽ phải")
        if "P.124a" in codes:
            forbidden_actions.append("không quay đầu")
        if "P.124c" in codes:
            forbidden_actions.append("không rẽ trái và không quay đầu")
        if "P.124d" in codes:
            forbidden_actions.append("không rẽ phải và không quay đầu")
        if vehicle_type in {"car", "truck", "bus"}:
            if "P.103b" in codes:
                forbidden_actions.append("ô tô không rẽ phải")
            if "P.103c" in codes:
                forbidden_actions.append("ô tô không rẽ trái")

        lines = [f"Đúng, với {vehicle_label}: bạn có thể đi thẳng nếu không có biển cấm đi thẳng/cấm đi vào theo hướng đó."]
        if forbidden_actions:
            lines.append("Các biển đang thấy chỉ cấm thao tác: " + "; ".join(forbidden_actions) + ".")
        if "P.117" in codes and vehicle_type in {"car", "truck", "bus"}:
            lines.append("Riêng P.117 hạn chế chiều cao: chỉ đi thẳng nếu xe và hàng không vượt trị số ghi trên biển.")
        speed_instruction = self._speed_instruction(signs)
        if speed_instruction != "giữ tốc độ an toàn":
            lines.append(f"Đồng thời {speed_instruction}.")
        lines.append("Kết luận: được đi thẳng, nhưng không được thực hiện hướng rẽ/quay đầu bị cấm và phải tuân thủ các hạn chế khác nếu có.")
        return "\n".join(lines)

    @staticmethod
    def _is_straight_question(message: str | None) -> bool:
        if not message:
            return False
        normalized = SignReasoner._normalize_message(message)
        straight_terms = ["đi thẳng", "di thang", "đi tiếp", "di tiep"]
        confirm_terms = ["phải không", "phai khong", "đúng không", "dung khong", "được không", "duoc khong", "phải ko", "phai ko"]
        return any(term in normalized for term in straight_terms) and (
            any(term in normalized for term in confirm_terms) or "?" in normalized
        )

    @staticmethod
    def _vehicle_label(vehicle_type: str) -> str:
        return {
            "motorcycle": "xe máy",
            "car": "ô tô",
            "truck": "xe tải",
            "bus": "xe khách/xe buýt",
            "bicycle": "xe đạp",
            "pedestrian": "người đi bộ",
        }.get(vehicle_type, "phương tiện")

    def _build_motorcycle_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        blocking_codes = {"P.101", "P.102", "P.104", "P.111a"}
        blocking_signs = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blocking_signs:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Với xe máy: không được đi tiếp nếu bạn đi vào hướng/phạm vi có hiệu lực của {names}."

        turn_instruction = self._turn_restriction_instruction(signs, "xe máy")

        speed_sign = self._find_speed_limit_sign(signs)
        speed_limit = speed_sign.get("speed_limit") if speed_sign else None
        speed_instruction = (
            f"giữ tốc độ không quá {speed_limit} km/h"
            if speed_limit
            else "không vượt quá trị số tốc độ ghi trên biển P.127"
            if speed_sign
            else "giữ tốc độ an toàn"
        )

        notes: list[str] = [
            f"Với xe máy: bạn có thể đi tiếp nếu làn/hướng bạn đi không có biển cấm xe máy hoặc cấm đi vào.",
            f"Việc cần làm ngay: {speed_instruction}, đi đúng làn dành cho xe máy nếu có biển/vạch chỉ dẫn.",
        ]
        if turn_instruction:
            notes.insert(1, turn_instruction)

        if "P.110a" in codes:
            notes.append("P.110a cấm xe đạp, không cấm xe máy; bạn không bị cấm chỉ vì biển này.")
        if "P.112" in codes:
            notes.append("P.112 cấm người đi bộ, không cấm xe máy; bạn vẫn cần quan sát người qua đường.")
        if "P.117" in codes:
            notes.append("P.117 hạn chế chiều cao; xe máy thông thường không bị ảnh hưởng, trừ khi chở hàng cao vượt trị số ghi trên biển.")
        if "P.103b" in codes:
            notes.append("P.103b cấm ô tô rẽ phải, không cấm xe máy 2 bánh/xe gắn máy rẽ phải nếu không có biển khác cấm.")
        if "P.103c" in codes:
            notes.append("P.103c cấm ô tô rẽ trái, không cấm xe máy 2 bánh/xe gắn máy rẽ trái nếu không có biển khác cấm.")
        parking_instruction = self._parking_instruction(signs)
        if parking_instruction:
            notes.append(parking_instruction)
        if any(sign.get("code", "").startswith("W.") for sign in signs):
            notes.append("Có biển cảnh báo giao nhau/nguy hiểm: giảm tốc, quan sát kỹ hai bên, giữ khoảng cách và sẵn sàng nhường đường.")

        if turn_instruction:
            notes.append("Kết luận: xe máy không bị cấm đi thẳng, nhưng không được thực hiện hướng rẽ/quay đầu bị biển cấm.")
        else:
            notes.append("Kết luận: với dữ liệu hiện có, xe máy được đi tiếp nhưng phải tuân thủ tốc độ/làn đường và tăng quan sát.")
        return "\n".join(notes)

    def _build_car_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        blocking_codes = {"P.101", "P.102", "P.103a"}
        blocking_signs = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blocking_signs:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Với ô tô: không được đi tiếp nếu bạn đi vào hướng/phạm vi có hiệu lực của {names}."
        turn_instruction = self._turn_restriction_instruction(signs, "ô tô")

        notes = [
            "Với ô tô: bạn có thể đi tiếp nếu hướng/làn bạn đi không có biển cấm ô tô hoặc cấm đi vào.",
            f"Việc cần làm ngay: {self._speed_instruction(signs)}, đi đúng làn và giữ khoảng cách an toàn.",
        ]
        if turn_instruction:
            notes.insert(1, turn_instruction)
        if "P.117" in codes:
            notes.append("P.117 hạn chế chiều cao: phải đối chiếu chiều cao xe và hàng hóa với trị số ghi trên biển trước khi đi qua.")
        if "P.110a" in codes:
            notes.append("P.110a cấm xe đạp, không cấm ô tô.")
        if "P.112" in codes:
            notes.append("P.112 cấm người đi bộ, không cấm ô tô; vẫn cần quan sát người qua đường.")
        parking_instruction = self._parking_instruction(signs)
        if parking_instruction:
            notes.append(parking_instruction)
        if any(sign.get("code", "").startswith("W.") for sign in signs):
            notes.append("Có biển cảnh báo: giảm tốc, quan sát kỹ và sẵn sàng nhường đường/xử lý tình huống.")
        notes.append("Kết luận: ô tô được đi tiếp nếu không vượt giới hạn chiều cao/tốc độ, không có biển cấm ô tô, và không thực hiện hướng rẽ/quay đầu bị cấm.")
        return "\n".join(notes)

    def _build_truck_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        blocking_codes = {"P.101", "P.102", "P.106a", "P.106b", "P.106c"}
        blocking_signs = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blocking_signs:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Với xe tải: không được đi tiếp nếu xe của bạn thuộc phạm vi cấm của {names}."
        turn_instruction = self._turn_restriction_instruction(signs, "xe tải")

        notes = [
            "Với xe tải: chỉ đi tiếp nếu tuyến/làn không có biển cấm xe tải và xe không vượt kích thước/tải trọng bị hạn chế.",
            f"Việc cần làm ngay: {self._speed_instruction(signs)}, kiểm tra chiều cao, tải trọng và hàng hóa trước khi đi qua.",
        ]
        if turn_instruction:
            notes.insert(1, turn_instruction)
        if "P.117" in codes:
            notes.append("P.117 đặc biệt quan trọng với xe tải: nếu chiều cao xe cộng hàng vượt trị số ghi trên biển thì không được đi vào.")
        if "P.110a" in codes:
            notes.append("P.110a cấm xe đạp, không cấm xe tải.")
        if "P.112" in codes:
            notes.append("P.112 cấm người đi bộ, không cấm xe tải.")
        parking_instruction = self._parking_instruction(signs)
        if parking_instruction:
            notes.append(parking_instruction)
        if any(sign.get("code", "").startswith("W.") for sign in signs):
            notes.append("Có biển cảnh báo: giảm tốc sớm vì xe tải cần quãng đường xử lý dài hơn.")
        notes.append("Kết luận: xe tải được đi tiếp nếu không bị biển cấm xe tải/kích thước/tải trọng, không thực hiện hướng rẽ/quay đầu bị cấm và phải tuân thủ tốc độ.")
        return "\n".join(notes)

    def _build_bus_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        blocking_codes = {"P.101", "P.102", "P.107"}
        blocking_signs = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blocking_signs:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Với xe khách/xe buýt: không được đi tiếp nếu xe của bạn thuộc phạm vi cấm của {names}."
        turn_instruction = self._turn_restriction_instruction(signs, "xe khách/xe buýt")

        notes = [
            "Với xe khách/xe buýt: bạn có thể đi tiếp nếu hướng/làn không có biển cấm xe khách hoặc cấm đi vào.",
            f"Việc cần làm ngay: {self._speed_instruction(signs)}, đi đúng làn và giữ khoảng cách an toàn.",
        ]
        if turn_instruction:
            notes.insert(1, turn_instruction)
        if "P.117" in codes:
            notes.append("P.117 hạn chế chiều cao: phải kiểm tra chiều cao xe trước khi qua hầm/cầu/đoạn hạn chế.")
        if "P.110a" in codes:
            notes.append("P.110a cấm xe đạp, không cấm xe khách/xe buýt.")
        if "P.112" in codes:
            notes.append("P.112 cấm người đi bộ, không cấm xe khách/xe buýt.")
        parking_instruction = self._parking_instruction(signs)
        if parking_instruction:
            notes.append(parking_instruction)
        if any(sign.get("code", "").startswith("W.") for sign in signs):
            notes.append("Có biển cảnh báo: giảm tốc, quan sát và chuẩn bị nhường đường/xử lý tình huống.")
        notes.append("Kết luận: xe khách/xe buýt được đi tiếp nếu không bị biển cấm, không thực hiện hướng rẽ/quay đầu bị cấm và phải tuân thủ tốc độ/chiều cao.")
        return "\n".join(notes)

    def _build_bicycle_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        blocking_codes = {"P.101", "P.102", "P.110a"}
        blocking_signs = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blocking_signs:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Với xe đạp: không được đi tiếp vào phạm vi có hiệu lực của {names}; hãy chọn lộ trình/làn được phép."
        turn_instruction = self._turn_restriction_instruction(signs, "xe đạp")

        notes = [
            "Với xe đạp: bạn có thể đi tiếp nếu không có biển cấm xe đạp/cấm đi vào theo hướng bạn đi.",
            "Việc cần làm ngay: đi sát phần đường/làn được phép, giảm tốc và quan sát kỹ.",
        ]
        if turn_instruction:
            notes.insert(1, turn_instruction)
        if "P.112" in codes:
            notes.append("P.112 cấm người đi bộ, không cấm xe đạp.")
        parking_instruction = self._parking_instruction(signs)
        if parking_instruction:
            notes.append(parking_instruction)
        if any(sign.get("code", "").startswith("W.") for sign in signs):
            notes.append("Có biển cảnh báo: giảm tốc, quan sát giao cắt và nhường đường khi cần.")
        notes.append("Kết luận: xe đạp được đi tiếp nếu không có P.110a/P.102/P.101 theo hướng bạn đi và không thực hiện hướng rẽ/quay đầu bị cấm.")
        return "\n".join(notes)

    def _turn_restriction_instruction(self, signs: list[dict[str, Any]], vehicle_label: str) -> str | None:
        codes = {sign.get("code") for sign in signs}
        restrictions: list[str] = []
        car_like = vehicle_label in {"ô tô", "xe tải", "xe khách/xe buýt", "các phương tiện thuộc phạm vi hiệu lực"}
        if "P.103b" in codes and car_like:
            restrictions.append("ô tô không được rẽ phải")
        if "P.103c" in codes and car_like:
            restrictions.append("ô tô không được rẽ trái")
        if "P.123a" in codes:
            restrictions.append("không được rẽ trái")
        if "P.123b" in codes:
            restrictions.append("không được rẽ phải")
        if "P.124a" in codes:
            restrictions.append("không được quay đầu")
        if "P.124c" in codes:
            restrictions.append("không được rẽ trái và không được quay đầu")
        if "P.124d" in codes:
            restrictions.append("không được rẽ phải và không được quay đầu")

        if not restrictions:
            return None
        return (
            f"Biển cấm hướng đi áp dụng cho {vehicle_label}: "
            + "; ".join(restrictions)
            + ". Nếu muốn tiếp tục, hãy đi theo hướng khác còn được phép; không hiểu là cấm đi thẳng toàn bộ."
        )

    def _build_turn_restriction_answer(self, signs: list[dict[str, Any]]) -> str | None:
        instruction = self._turn_restriction_instruction(signs, "các phương tiện thuộc phạm vi hiệu lực")
        if not instruction:
            return None
        return (
            instruction
            + "\nKết luận: không được thực hiện hướng rẽ/quay đầu bị cấm; nếu không có biển cấm đi thẳng hoặc cấm hướng khác, bạn có thể chọn hướng còn hợp lệ."
        )

    @staticmethod
    def _is_turn_restriction(sign: dict[str, Any]) -> bool:
        return sign.get("code") in {"P.123a", "P.123b", "P.124a", "P.124c", "P.124d"}

    @staticmethod
    def _has_text_match(signs: list[dict[str, Any]]) -> bool:
        return any(sign.get("text_match") for sign in signs)

    def _build_parking_restriction_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        has_no_stopping = "P.130" in codes
        no_parking_codes = {"P.131a", "P.131b", "P.131c"} & codes
        if not has_no_stopping and not no_parking_codes:
            return None

        lines: list[str] = []
        if has_no_stopping:
            lines.append("Biển P.130 cấm dừng xe và đỗ xe trong phạm vi hiệu lực; bạn vẫn được đi qua nhưng không được dừng/đỗ tại đó.")
        if no_parking_codes:
            names = ", ".join(sorted(no_parking_codes))
            lines.append(f"Biển {names} chỉ cấm đỗ xe; không cấm bạn đi tiếp và cũng không bắt buộc phải dừng lại.")
        lines.append("Kết luận: nếu bạn đang lưu thông thì tiếp tục đi bình thường theo làn/hướng hợp lệ; chỉ không được đỗ xe ở phía đường chịu hiệu lực của biển.")
        return "\n".join(lines)

    def _build_speed_parking_answer(self, signs: list[dict[str, Any]], message: str | None) -> str | None:
        speed_sign = self._find_speed_limit_sign(signs)
        if not speed_sign:
            return None

        codes = {sign.get("code") for sign in signs}
        parking_codes = {"P.130", "P.131a", "P.131b", "P.131c"} & codes
        if not parking_codes and not self._is_speed_question(message):
            return None
        if not (self._is_speed_question(message) or self._is_action_question(message) or self._is_movement_question(message)):
            return None

        speed_limit = speed_sign.get("speed_limit")
        current_speed = self._extract_current_speed(message, speed_limit)
        lines: list[str] = [
            "Bạn vẫn có thể tiếp tục đi nếu làn/hướng đang đi không có biển cấm đi vào hoặc cấm hướng đi riêng.",
        ]

        if speed_limit and current_speed and current_speed > speed_limit:
            lines.append(
                f"Cần giảm tốc độ từ {current_speed} km/h xuống không quá {speed_limit} km/h theo biển P.127."
            )
        elif speed_limit:
            lines.append(f"Cần giữ tốc độ không quá {speed_limit} km/h theo biển P.127.")
        else:
            lines.append("Cần giữ tốc độ không vượt quá trị số km/h ghi trên biển P.127.")

        if "P.130" in parking_codes:
            lines.append("Không được dừng xe hoặc đỗ xe trong phạm vi hiệu lực của biển P.130.")
        no_parking_codes = sorted(parking_codes & {"P.131a", "P.131b", "P.131c"})
        if no_parking_codes:
            lines.append(
                f"Không được đỗ xe ở phía đường chịu hiệu lực của biển {', '.join(no_parking_codes)}; biển này không cấm xe đang lưu thông đi qua."
            )

        lines.append("Kết luận: đi tiếp được, nhưng phải giảm/giữ đúng tốc độ và không dừng/đỗ trái quy định.")
        return "\n".join(lines)

    def _parking_instruction(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        if "P.130" in codes:
            return "P.130 cấm dừng và đỗ xe; bạn vẫn được đi qua nhưng không được dừng/đỗ trong phạm vi hiệu lực."
        if any(code in codes for code in {"P.131a", "P.131b", "P.131c"}):
            return "Biển P.131 chỉ cấm đỗ xe; bạn vẫn được đi qua, nhưng không được đỗ xe ở phía đường chịu hiệu lực của biển."
        return None

    def _build_pedestrian_answer(self, signs: list[dict[str, Any]]) -> str | None:
        codes = {sign.get("code") for sign in signs}
        blocking_codes = {"P.112", "P.101", "P.102"}
        blocking_signs = [sign for sign in signs if sign.get("code") in blocking_codes]
        if blocking_signs:
            names = ", ".join(f"{sign.get('code')} ({sign.get('name')})" for sign in blocking_signs)
            return f"Với người đi bộ: không được đi vào phạm vi có hiệu lực của {names}; hãy tìm lối đi bộ hoặc vị trí qua đường hợp pháp."

        notes = [
            "Với người đi bộ: bạn chỉ nên đi ở vỉa hè, lối đi bộ hoặc vị trí qua đường được phép.",
        ]
        if "P.110a" in codes:
            notes.append("P.110a cấm xe đạp, không cấm người đi bộ.")
        if any(sign.get("code", "").startswith("W.") for sign in signs):
            notes.append("Có biển cảnh báo giao nhau/nguy hiểm: quan sát kỹ phương tiện và không băng qua tùy tiện.")
        notes.append("Kết luận: người đi bộ được tiếp tục chỉ khi khu vực không có biển cấm người đi bộ và có lối đi hợp pháp.")
        return "\n".join(notes)

    def _speed_instruction(self, signs: list[dict[str, Any]]) -> str:
        speed_sign = self._find_speed_limit_sign(signs)
        if not speed_sign:
            return "giữ tốc độ an toàn"
        speed_limit = speed_sign.get("speed_limit")
        if speed_limit:
            return f"giữ tốc độ không quá {speed_limit} km/h theo biển P.127"
        return "không vượt quá trị số tốc độ ghi trên biển P.127"

    @staticmethod
    def _extract_current_speed(message: str | None, speed_limit: int | None = None) -> int | None:
        if not message:
            return None
        import re

        speeds = [
            int(value)
            for value in re.findall(
                r"(\d{2,3})\s*(?:km/h|kmh|km)?",
                SignReasoner._normalize_message(message),
            )
        ]
        for speed in speeds:
            if speed_limit is None or speed != speed_limit:
                return speed
        return None

    @staticmethod
    def _normalize_message(message: str) -> str:
        return unicodedata.normalize("NFC", message).lower()

    def _build_penalty_warning(self, signs: list[dict[str, Any]], message: str | None) -> str | None:
        if not self.penalty_service:
            return None
        sign_codes = [s.get("code") for s in signs if s.get("code")]
        if not sign_codes:
            return None
        speed_over = self._calc_speed_over_from_message(signs, message)
        penalty_text = self.penalty_service.format_penalty_context(sign_codes, speed_over=speed_over)
        if not penalty_text:
            return None
        return penalty_text

    @staticmethod
    def _calc_speed_over_from_message(signs: list[dict[str, Any]], message: str | None) -> int | None:
        speed_limit = None
        for s in signs:
            if s.get("code") == "P.127" and s.get("speed_limit"):
                speed_limit = s["speed_limit"]
                break
        if not message:
            return None
        speeds = [int(v) for v in _re_module.findall(r"(\d{2,3})\s*(?:km/?h?)?", message.lower()) if 10 <= int(v) <= 200]
        for sp in speeds:
            if speed_limit is None or sp != speed_limit:
                if speed_limit and sp > speed_limit:
                    return sp - speed_limit
        return None
