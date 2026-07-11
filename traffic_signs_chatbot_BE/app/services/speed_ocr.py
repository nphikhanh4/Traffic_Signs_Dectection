import re
import shutil
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image


class SpeedLimitOCR:
    COMMON_SPEED_LIMITS = {20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120}

    def __init__(self, enabled: bool = True, tesseract_cmd: str | None = None) -> None:
        self.enabled = enabled
        self.tesseract_cmd = tesseract_cmd
        self.last_error: str | None = None
        self.last_texts: list[str] = []
        self.last_candidates: list[int] = []
        self.last_visual_candidate: int | None = None
        self.last_visual_debug: dict[str, Any] = {}

    def enrich_detections(self, image: Image.Image, detections: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not self.enabled:
            return detections

        for detection in detections:
            if detection.get("code") != "P.127" or detection.get("speed_limit"):
                continue
            speed_limit = self.read_speed_limit(image, detection)
            detection["ocr_text"] = " | ".join(text for text in self.last_texts if text).strip() or None
            detection["ocr_candidates"] = self.last_candidates
            detection["ocr_visual_candidate"] = self.last_visual_candidate
            detection["ocr_visual_debug"] = self.last_visual_debug
            if speed_limit:
                detection["speed_limit"] = speed_limit
                detection["ocr_error"] = None
            elif self.last_error:
                detection["ocr_error"] = self.last_error
        return detections

    def read_speed_limit(self, image: Image.Image, detection: dict[str, Any]) -> int | None:
        self.last_error = None
        self.last_texts = []
        self.last_candidates = []
        self.last_visual_candidate = None
        self.last_visual_debug = {}
        if self.tesseract_cmd and not Path(self.tesseract_cmd).exists():
            self.last_error = f"Tesseract executable not found: {self.tesseract_cmd}"
            return None
        if not self.tesseract_cmd and not shutil.which("tesseract"):
            self.last_error = "Tesseract executable not found in PATH"
            return None

        crop = self._crop_detection(image, detection.get("bbox"))
        if crop is None:
            self.last_error = "Invalid detection bbox for OCR crop"
            return None

        try:
            import pytesseract
            if self.tesseract_cmd:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd

            # Phase 1: Visual analysis — fast (~5ms), no Tesseract
            visual_candidate = self._visual_speed_candidate(crop)
            self.last_visual_candidate = visual_candidate
            if visual_candidate:
                self.last_candidates.append(visual_candidate)

            # Phase 2: Quick OCR — best 3-4 variants, PSM 7 only
            fast_variants = self._fast_preprocess(crop)
            candidates: list[int] = []
            for variant in fast_variants:
                text = pytesseract.image_to_string(
                    variant,
                    config="--psm 7 --oem 3 -c tessedit_char_whitelist=0123456789",
                ).strip()
                if text:
                    self.last_texts.append(text)
                candidates.extend(self._extract_speed_candidates(text))

            chosen = self._choose_speed(candidates)

            # Early exit: OCR and visual agree, or OCR found common speed
            if chosen and (chosen == visual_candidate or not visual_candidate):
                self.last_candidates.extend(candidates)
                return chosen
            if chosen and visual_candidate and chosen == visual_candidate:
                self.last_candidates.extend(candidates)
                return chosen

            # Phase 3: Full OCR — only if quick path inconclusive
            full_variants = self._preprocess_variants(crop)
            for variant in full_variants:
                text = pytesseract.image_to_string(
                    variant,
                    config="--psm 7 --oem 3 -c tessedit_char_whitelist=0123456789",
                ).strip()
                if text:
                    self.last_texts.append(text)
                new_candidates = self._extract_speed_candidates(text)
                candidates.extend(new_candidates)
                # Early exit: got enough agreement
                current = self._choose_speed(candidates)
                if current and candidates.count(current) >= 3:
                    break

            self.last_candidates.extend(candidates)
            if not candidates:
                self.last_error = "OCR ran but no speed digits were found"

            chosen = self._choose_speed(candidates)
            return self._merge_ocr_and_visual_candidate(chosen, visual_candidate)
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            return None

    def status(self) -> dict[str, Any]:
        package_available = True
        try:
            import pytesseract  # noqa: F401
        except Exception:
            package_available = False

        executable = self.tesseract_cmd or shutil.which("tesseract")
        executable_exists = bool(executable and Path(executable).exists())
        return {
            "enabled": self.enabled,
            "package_available": package_available,
            "tesseract_cmd": executable,
            "tesseract_available": executable_exists,
            "last_error": self.last_error,
        }

    # ── Crop ──────────────────────────────────────────────────────────────

    @staticmethod
    def _crop_detection(image: Image.Image, bbox: Any) -> Image.Image | None:
        if not bbox or len(bbox) != 4:
            return None

        width, height = image.size
        x1, y1, x2, y2 = [float(value) for value in bbox]
        box_width = max(x2 - x1, 1)
        box_height = max(y2 - y1, 1)
        margin_x = box_width * 0.1
        margin_y = box_height * 0.1

        left = max(int(x1 - margin_x), 0)
        top = max(int(y1 - margin_y), 0)
        right = min(int(x2 + margin_x), width)
        bottom = min(int(y2 + margin_y), height)
        if right <= left or bottom <= top:
            return None
        return image.crop((left, top, right, bottom))

    @staticmethod
    def _inner_number_region(rgb: np.ndarray) -> np.ndarray | None:
        """Detect red circle border and extract inner white area.
        Falls back to fixed ratio if circle detection fails."""
        height, width = rgb.shape[:2]
        if width < 20 or height < 20:
            return None

        inner = _detect_inner_circle(rgb)
        if inner is not None:
            return inner

        left = int(width * 0.2)
        right = int(width * 0.8)
        top = int(height * 0.2)
        bottom = int(height * 0.8)
        if right <= left or bottom <= top:
            return None
        return rgb[top:bottom, left:right]

    # ── Preprocessing ────────────────────────────────────────────────────

    def _fast_preprocess(self, crop: Image.Image) -> list[Image.Image]:
        """3-4 best variants only — for quick OCR pass."""
        rgb = np.array(crop.convert("RGB"))
        inner = self._inner_number_region(rgb)
        source = inner if inner is not None else rgb

        gray = cv2.cvtColor(source, cv2.COLOR_RGB2GRAY) if len(source.shape) == 3 else source
        scale = max(1, 64 / max(gray.shape[0], 1))
        resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(4, 4))
        enhanced = clahe.apply(resized)
        blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)

        _, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        _, otsu_inv = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        adaptive = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 5)

        return [Image.fromarray(_pad_image(v)) for v in [otsu, otsu_inv, adaptive, enhanced]]

    def _preprocess_variants(self, crop: Image.Image) -> list[Image.Image]:
        rgb = np.array(crop.convert("RGB"))
        regions = [rgb]
        inner = self._inner_number_region(rgb)
        if inner is not None:
            regions.append(inner)

        color_digits = _color_digit_mask(rgb)
        if color_digits is not None:
            regions.append(color_digits)

        variants: list[np.ndarray] = []
        for item in regions:
            gray = cv2.cvtColor(item, cv2.COLOR_RGB2GRAY) if len(item.shape) == 3 else item
            target_h = 64
            scale = max(1, target_h / max(gray.shape[0], 1))
            resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

            clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(4, 4))
            enhanced = clahe.apply(resized)
            blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)
            bilateral = cv2.bilateralFilter(enhanced, 5, 50, 50)

            _, otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            _, otsu_inv = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            _, bil_otsu = cv2.threshold(bilateral, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            for block_size in (21, 31):
                adaptive = cv2.adaptiveThreshold(
                    blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, block_size, 5,
                )
                variants.append(adaptive)

            for thresh_val in (100, 130, 160):
                _, fixed = cv2.threshold(blurred, thresh_val, 255, cv2.THRESH_BINARY)
                variants.append(fixed)

            kernel_small = np.ones((2, 2), np.uint8)
            kernel_med = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

            variants.extend([
                enhanced,
                otsu,
                otsu_inv,
                bil_otsu,
                cv2.morphologyEx(otsu, cv2.MORPH_CLOSE, kernel_small),
                cv2.morphologyEx(otsu_inv, cv2.MORPH_CLOSE, kernel_small),
                cv2.morphologyEx(otsu, cv2.MORPH_OPEN, kernel_med),
            ])

        return [Image.fromarray(_pad_image(v)) for v in variants]

    # ── Visual analysis ──────────────────────────────────────────────────

    def _visual_speed_candidate(self, crop: Image.Image) -> int | None:
        rgb = np.array(crop.convert("RGB"))
        inner = self._inner_number_region(rgb)
        if inner is None:
            return None

        gray = cv2.cvtColor(inner, cv2.COLOR_RGB2GRAY)
        target_h = 80
        scale = max(1, target_h / max(gray.shape[0], 1))
        resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4))
        enhanced = clahe.apply(resized)
        blurred = cv2.GaussianBlur(enhanced, (3, 3), 0)

        digit_mask = cv2.inRange(blurred, 0, 120)
        kernel = np.ones((3, 3), np.uint8)
        digit_mask = cv2.morphologyEx(digit_mask, cv2.MORPH_OPEN, kernel)
        digit_mask = cv2.morphologyEx(digit_mask, cv2.MORPH_CLOSE, kernel)

        color_mask = _color_digit_mask(inner)
        if color_mask is not None:
            color_gray = color_mask if len(color_mask.shape) == 2 else cv2.cvtColor(color_mask, cv2.COLOR_RGB2GRAY)
            color_resized = cv2.resize(color_gray, (digit_mask.shape[1], digit_mask.shape[0]), interpolation=cv2.INTER_CUBIC)
            _, color_bin = cv2.threshold(color_resized, 127, 255, cv2.THRESH_BINARY_INV)
            digit_mask = cv2.bitwise_or(digit_mask, color_bin)

        components = _digit_components(digit_mask)

        if len(components) >= 2:
            first = components[0]
            second = components[1]
            first_holes = _count_holes(first["image"])
            second_holes = _count_holes(second["image"])

            first_digit = _classify_digit(first["image"], first_holes)
            second_digit = _classify_digit(second["image"], second_holes)

            self.last_visual_debug = {
                "method": "two_component",
                "first_holes": int(first_holes),
                "second_holes": int(second_holes),
                "first_digit": first_digit,
                "second_digit": second_digit,
                "num_components": len(components),
            }

            if first_digit is not None and second_digit is not None:
                value = first_digit * 10 + second_digit
                if value in self.COMMON_SPEED_LIMITS:
                    return value

            if first_holes >= 2 and second_holes >= 1:
                return 80

        candidate = self._single_mask_analysis(digit_mask)
        if candidate:
            return candidate

        return None

    def _single_mask_analysis(self, mask: np.ndarray) -> int | None:
        ys, xs = np.where(mask > 0)
        if len(xs) == 0 or len(ys) == 0:
            self.last_visual_debug = {"reason": "empty_digit_mask"}
            return None

        x1, x2 = int(xs.min()), int(xs.max())
        y1, y2 = int(ys.min()), int(ys.max())
        digit_area = mask[y1:y2 + 1, x1:x2 + 1]
        if digit_area.size == 0:
            return None

        projection = np.sum(digit_area > 0, axis=0)
        width = digit_area.shape[1]
        start = max(int(width * 0.3), 1)
        end = min(int(width * 0.7), width - 1)
        if end <= start:
            return None

        valley_offset = int(np.argmin(projection[start:end]))
        split = start + valley_offset
        first_digit = digit_area[:, :split]
        second_digit = digit_area[:, split:]

        if first_digit.shape[1] < width * 0.15 or second_digit.shape[1] < width * 0.15:
            split = width // 2
            first_digit = digit_area[:, :split]
            second_digit = digit_area[:, split:]

        kernel = np.ones((3, 3), np.uint8)
        first_digit = cv2.morphologyEx(first_digit, cv2.MORPH_CLOSE, kernel)
        second_digit = cv2.morphologyEx(second_digit, cv2.MORPH_CLOSE, kernel)

        first_holes = _count_holes(first_digit)
        second_holes = _count_holes(second_digit)

        d1 = _classify_digit(first_digit, first_holes)
        d2 = _classify_digit(second_digit, second_holes)

        self.last_visual_debug = {
            "method": "single_mask_split",
            "split": int(split),
            "width": int(width),
            "first_holes": int(first_holes),
            "second_holes": int(second_holes),
            "first_digit": d1,
            "second_digit": d2,
        }

        if d1 is not None and d2 is not None:
            value = d1 * 10 + d2
            if value in self.COMMON_SPEED_LIMITS:
                return value

        if first_holes >= 2:
            return 80
        if first_holes == 0:
            return 50
        return None

    # ── Merge & choose ───────────────────────────────────────────────────

    @staticmethod
    def _merge_ocr_and_visual_candidate(ocr_candidate: int | None, visual_candidate: int | None) -> int | None:
        if ocr_candidate and visual_candidate:
            if ocr_candidate == visual_candidate:
                return ocr_candidate
            if visual_candidate == 80 and ocr_candidate in (60, 30):
                return 80
            if visual_candidate == 50 and ocr_candidate in (60, 80, 30):
                return 50
            if ocr_candidate in SpeedLimitOCR.COMMON_SPEED_LIMITS:
                return ocr_candidate
        return ocr_candidate or visual_candidate

    @staticmethod
    def _extract_speed_candidates(text: str) -> list[int]:
        candidates = []
        for value in re.findall(r"\d{2,3}", text or ""):
            speed = int(value)
            if speed in SpeedLimitOCR.COMMON_SPEED_LIMITS:
                candidates.append(speed)
        return candidates

    @staticmethod
    def _choose_speed(candidates: list[int]) -> int | None:
        if not candidates:
            return None
        counts: dict[int, int] = {}
        for speed in candidates:
            counts[speed] = counts.get(speed, 0) + 1
        ranked = sorted(
            counts,
            key=lambda speed: (counts[speed], speed % 10 == 0),
            reverse=True,
        )
        return ranked[0]


# ── Standalone helpers (no self) ─────────────────────────────────────────

def _detect_inner_circle(rgb: np.ndarray) -> np.ndarray | None:
    """Detect the red circular border of P.127 and return the inner white region."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    mask_low = cv2.inRange(hsv, np.array([0, 70, 50]), np.array([10, 255, 255]))
    mask_high = cv2.inRange(hsv, np.array([160, 70, 50]), np.array([180, 255, 255]))
    red_mask = cv2.bitwise_or(mask_low, mask_high)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    largest = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(largest)
    h, w = rgb.shape[:2]
    if area < w * h * 0.15:
        return None

    (cx, cy), radius = cv2.minEnclosingCircle(largest)
    cx, cy, radius = int(cx), int(cy), int(radius)
    inner_r = int(radius * 0.62)
    if inner_r < 8:
        return None

    y1 = max(cy - inner_r, 0)
    y2 = min(cy + inner_r, h)
    x1 = max(cx - inner_r, 0)
    x2 = min(cx + inner_r, w)
    if x2 <= x1 or y2 <= y1:
        return None
    return rgb[y1:y2, x1:x2]


def _color_digit_mask(rgb: np.ndarray) -> np.ndarray | None:
    """Extract dark digits on white/light background using color information."""
    if len(rgb.shape) != 3:
        return None
    h, w = rgb.shape[:2]
    if w < 10 or h < 10:
        return None

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)

    white_mask = cv2.inRange(hsv, np.array([0, 0, 160]), np.array([180, 60, 255]))
    dark_mask = cv2.inRange(gray, 0, 90)

    white_ratio = np.count_nonzero(white_mask) / max(white_mask.size, 1)
    if white_ratio < 0.15:
        return None

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_OPEN, kernel)
    dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_CLOSE, kernel)

    result = cv2.bitwise_not(dark_mask)
    return cv2.cvtColor(result, cv2.COLOR_GRAY2RGB)


def _classify_digit(binary_image: np.ndarray, holes: int) -> int | None:
    """Classify a single digit based on holes and shape features."""
    h, w = binary_image.shape[:2]
    if h < 5 or w < 3:
        return None

    total_pixels = np.count_nonzero(binary_image)
    density = total_pixels / max(h * w, 1)

    top_half = binary_image[:h // 2, :]
    bottom_half = binary_image[h // 2:, :]
    top_density = np.count_nonzero(top_half) / max(top_half.size, 1)
    bottom_density = np.count_nonzero(bottom_half) / max(bottom_half.size, 1)

    left_half = binary_image[:, :w // 2]
    right_half = binary_image[:, w // 2:]
    left_density = np.count_nonzero(left_half) / max(left_half.size, 1)
    right_density = np.count_nonzero(right_half) / max(right_half.size, 1)

    top_right = binary_image[:h // 2, w // 2:]
    top_right_density = np.count_nonzero(top_right) / max(top_right.size, 1)

    bottom_left = binary_image[h // 2:, :w // 2]
    bottom_left_density = np.count_nonzero(bottom_left) / max(bottom_left.size, 1)

    if holes >= 2:
        return 8
    if holes == 1:
        if top_density > bottom_density * 1.3:
            return 9
        if bottom_density > top_density * 1.3:
            return 6
        aspect = w / max(h, 1)
        if aspect > 0.55:
            return 0
        return 0
    # holes == 0
    if density < 0.15:
        return 1
    if top_right_density < 0.15 and bottom_left_density > 0.3:
        return 7
    if top_density > bottom_density * 1.2 and right_density < left_density * 0.7:
        return 7
    if bottom_left_density < 0.15 and top_density > 0.25:
        return 3
    if density > 0.25 and abs(top_density - bottom_density) < 0.15:
        return 5
    if top_right_density > 0.3 and bottom_left_density < 0.2:
        return 2
    return 5


def _digit_components(mask: np.ndarray) -> list[dict[str, Any]]:
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    height, width = mask.shape[:2]
    min_area = max(15, int(width * height * 0.003))
    components: list[dict[str, Any]] = []

    for label in range(1, num_labels):
        x, y, w, h, area = stats[label]
        if area < min_area:
            continue
        if h < height * 0.2 or w < width * 0.04:
            continue
        if h > height * 0.98 or w > width * 0.7:
            continue
        roi = (labels[y:y + h, x:x + w] == label).astype("uint8") * 255
        components.append({"x": x, "image": roi})

    components.sort(key=lambda item: item["x"])
    return components


def _count_holes(binary_digit: np.ndarray) -> int:
    padded = cv2.copyMakeBorder(binary_digit, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=0)
    contours, hierarchy = cv2.findContours(padded, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return 0

    holes = 0
    hierarchy_items = hierarchy[0]
    digit_area = max(cv2.countNonZero(padded), 1)
    for index, item in enumerate(hierarchy_items):
        parent = item[3]
        if parent == -1:
            continue
        area = cv2.contourArea(contours[index])
        if area >= digit_area * 0.025:
            holes += 1
    return holes


def _pad_image(image: np.ndarray) -> np.ndarray:
    return cv2.copyMakeBorder(image, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)


def normalize_tesseract_cmd(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    if not value or value.startswith("your_"):
        return None
    return str(Path(value))
