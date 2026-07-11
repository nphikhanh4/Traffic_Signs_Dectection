from io import BytesIO

from PIL import Image


def read_image_from_bytes(content: bytes) -> Image.Image:
    image = Image.open(BytesIO(content))
    return image.convert("RGB")

