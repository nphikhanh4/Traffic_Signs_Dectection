import json
from pathlib import Path
from typing import Any


class PenaltyService:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.metadata: dict[str, Any] = {}
        self.penalties: list[dict[str, Any]] = []
        self.by_sign_code: dict[str, list[dict[str, Any]]] = {}
        self.general_penalty: dict[str, Any] | None = None
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        with self.path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        self.metadata = data.get("metadata", {})
        self.penalties = data.get("penalties", [])
        for p in self.penalties:
            if p.get("id") == "general_sign_violation":
                self.general_penalty = p
            for code in p.get("sign_codes", []):
                self.by_sign_code.setdefault(code, []).append(p)

    def lookup(self, sign_codes: list[str]) -> list[dict[str, Any]]:
        seen_ids: set[str] = set()
        results: list[dict[str, Any]] = []
        for code in sign_codes:
            for p in self.by_sign_code.get(code, []):
                pid = p.get("id", "")
                if pid not in seen_ids:
                    seen_ids.add(pid)
                    results.append(p)
        return results

    def lookup_speed(self, speed_over: int) -> dict[str, Any] | None:
        for p in self.penalties:
            if p.get("violation_type") != "speed":
                continue
            lo = p.get("speed_over_min", 0)
            hi = p.get("speed_over_max")
            if hi is None:
                if speed_over >= lo:
                    return p
            elif lo <= speed_over < hi:
                return p
        return None

    def format_penalty_context(
        self,
        sign_codes: list[str],
        speed_over: int | None = None,
    ) -> str:
        items = self.lookup(sign_codes)
        if speed_over is not None and speed_over > 0:
            speed_penalty = self.lookup_speed(speed_over)
            items = [i for i in items if i.get("violation_type") != "speed"]
            if speed_penalty:
                items = [speed_penalty] + items
        elif any(code == "P.127" for code in sign_codes):
            speed_items = [i for i in items if i.get("violation_type") == "speed"]
            non_speed = [i for i in items if i.get("violation_type") != "speed"]
            items = speed_items + non_speed

        if not items:
            return ""

        blocks: list[str] = []
        for item in items:
            block = self._format_one(item)
            if block:
                blocks.append(block)

        if not blocks:
            return ""

        source = self.metadata.get("source", "Nghị định 168/2024/NĐ-CP")
        header = f"Mức xử phạt theo {source}:"
        return header + "\n" + "\n".join(blocks)

    @staticmethod
    def _format_one(penalty: dict[str, Any]) -> str:
        violation = penalty.get("violation", "")
        vehicles = penalty.get("vehicles", {})
        lines = [f"- Vi phạm: {violation}"]
        for vtype, label in [("oto", "Ô tô"), ("xe_may", "Xe máy")]:
            v = vehicles.get(vtype)
            if not v:
                continue
            fine_min = v.get("fine_min", 0)
            fine_max = v.get("fine_max", 0)
            points = v.get("license_points", 0)
            ref = v.get("reference", "")
            fine_text = f"{_format_vnd(fine_min)} - {_format_vnd(fine_max)}"
            point_text = f", trừ {points} điểm GPLX" if points else ""
            lines.append(f"  + {label}: phạt {fine_text}{point_text} ({ref})")
        return "\n".join(lines)


def _format_vnd(amount: int) -> str:
    if amount >= 1_000_000:
        millions = amount / 1_000_000
        if millions == int(millions):
            return f"{int(millions)} triệu đồng"
        return f"{millions:.1f} triệu đồng"
    if amount >= 1000:
        return f"{amount // 1000}.000 đồng"
    return f"{amount} đồng"
