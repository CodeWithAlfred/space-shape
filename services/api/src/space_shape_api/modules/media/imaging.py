"""Pure image handling: validate, strip metadata, resize, hash. No database, no storage."""

import hashlib
from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

FORMAT_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


class ImageRejected(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Variant:
    name: str
    width: int
    height: int
    data: bytes


@dataclass(frozen=True, slots=True)
class Processed:
    width: int
    height: int
    sha256: str
    phash: int
    variants: list[Variant]


def dhash(image: Image.Image) -> int:
    """64-bit difference hash, stored as a signed integer. Similar pictures differ in few bits."""
    pixels = image.convert("L").resize((9, 8), Image.Resampling.LANCZOS).tobytes()
    bits = 0
    for row in range(8):
        for col in range(8):
            bits = (bits << 1) | int(pixels[row * 9 + col] > pixels[row * 9 + col + 1])
    return bits - (1 << 64) if bits >= 1 << 63 else bits


def hamming(a: int, b: int) -> int:
    return bin((a ^ b) & ((1 << 64) - 1)).count("1")


def _decode(data: bytes, declared_type: str, max_pixels: int) -> Image.Image:
    """Open the file, check it is really the declared type, and decode every pixel."""
    try:
        image = Image.open(BytesIO(data))
        detected = FORMAT_TYPES.get(image.format or "")
        width, height = image.size
        if detected is None or detected != declared_type:
            raise ImageRejected("file_type_mismatch")
        if width * height > max_pixels:
            raise ImageRejected("image_too_large")
        image.load()  # corrupt or truncated files fail here
    except ImageRejected:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise ImageRejected("not_a_valid_image") from None
    return image


def _prepare(image: Image.Image, *, allow_alpha: bool = True) -> Image.Image:
    image = ImageOps.exif_transpose(image)  # apply the camera's rotation before metadata is lost
    has_alpha = allow_alpha and (image.mode in ("RGBA", "LA") or "transparency" in image.info)
    return image.convert("RGBA" if has_alpha else "RGB")


def _encode(image: Image.Image, widths: dict[str, int], quality: int) -> list[Variant]:
    """Re-encode from pixels, which drops every metadata block including GPS."""
    width, height = image.size
    outputs: list[Variant] = []
    for name, target in widths.items():
        new_width = min(target, width)  # never enlarge
        new_height = max(1, round(height * new_width / width))
        resized = (
            image
            if new_width == width
            else image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        )
        buffer = BytesIO()
        resized.save(buffer, "WEBP", quality=quality, method=4)
        outputs.append(Variant(name, resized.width, resized.height, buffer.getvalue()))
    return outputs


def process(
    data: bytes, declared_type: str, *, max_pixels: int, variants: dict[str, int]
) -> Processed:
    """A normal photo or floor plan."""
    sha256 = hashlib.sha256(data).hexdigest()
    image = _prepare(_decode(data, declared_type, max_pixels))
    return Processed(*image.size, sha256, dhash(image), _encode(image, variants, 80))


def process_panorama(
    data: bytes,
    declared_type: str,
    *,
    max_pixels: int,
    variants: dict[str, int],
    aspect_tolerance: float,
) -> Processed:
    """A 360 degree panorama in equirectangular form, which is twice as wide as it is tall."""
    sha256 = hashlib.sha256(data).hexdigest()
    image = _prepare(_decode(data, declared_type, max_pixels), allow_alpha=False)
    width, height = image.size
    if abs(width / height - 2.0) / 2.0 > aspect_tolerance:
        raise ImageRejected("not_equirectangular")
    return Processed(width, height, sha256, dhash(image), _encode(image, variants, 82))
