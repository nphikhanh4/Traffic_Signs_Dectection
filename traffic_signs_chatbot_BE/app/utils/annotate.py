import base64
from io import BytesIO
from typing import Any

from PIL import Image, ImageDraw, ImageFont


BOX_COLORS = ["#1A7FD4", "#27AE60", "#E74C3C", "#F5A623", "#8E44AD", "#16A085"]


def build_annotated_image_data_url(
    image: Image.Image,
    detections: list[dict[str, Any]],
    max_width: int = 1400,
) -> str | None:
    if not detections:
        return None

    annotated = image.convert("RGB")
    scale = 1.0
    if annotated.width > max_width:
        scale = max_width / annotated.width
        annotated = annotated.resize((max_width, int(annotated.height * scale)))

    draw = ImageDraw.Draw(annotated)
    font = _load_font(size=max(16, int(annotated.width * 0.018)))

    for index, detection in enumerate(detections):
        bbox = detection.get("bbox")
        if not bbox or len(bbox) != 4:
            continue

        x1, y1, x2, y2 = [float(value) * scale for value in bbox]
        color = BOX_COLORS[index % len(BOX_COLORS)]
        label = _format_label(detection)

        line_width = max(3, int(annotated.width * 0.003))
        draw.rectangle((x1, y1, x2, y2), outline=color, width=line_width)

        text_bbox = draw.textbbox((0, 0), label, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        padding_x = 8
        padding_y = 5
        label_top = max(0, y1 - text_height - padding_y * 2 - 2)
        label_box = (
            x1,
            label_top,
            min(annotated.width, x1 + text_width + padding_x * 2),
            label_top + text_height + padding_y * 2,
        )
        draw.rectangle(label_box, fill=color)
        draw.text((label_box[0] + padding_x, label_box[1] + padding_y - 1), label, fill="white", font=font)

    buffer = BytesIO()
    annotated.save(buffer, format="JPEG", quality=88, optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def build_image_data_url(image: Image.Image, max_width: int = 1000) -> str:
    output = image.convert("RGB")
    if output.width > max_width:
        scale = max_width / output.width
        output = output.resize((max_width, int(output.height * scale)))

    buffer = BytesIO()
    output.save(buffer, format="JPEG", quality=84, optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _format_label(detection: dict[str, Any]) -> str:
    code = detection.get("code") or detection.get("label") or "unknown"
    confidence = detection.get("confidence")
    speed_limit = detection.get("speed_limit")
    if speed_limit:
        code = f"{code} {speed_limit}km/h"
    if confidence is not None:
        return f"{code} {round(float(confidence) * 100)}%"
    return str(code)


def _load_font(size: int) -> ImageFont.ImageFont:
    for font_name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(font_name, size=size)
        except OSError:
            continue
    return ImageFont.load_default()
