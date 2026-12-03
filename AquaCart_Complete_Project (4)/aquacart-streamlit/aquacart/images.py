"""Photo handling: shrink uploads so the SQLite file stays small and pages load fast."""
from __future__ import annotations

import io

MAX_SIDE = 960


def sniff_mime(data: bytes) -> str | None:
    """Identify an image by its magic bytes (never trust the browser-supplied type)."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    return None


def compress(data: bytes) -> tuple[bytes, str]:
    """Return (bytes, mime). Re-encodes to a <=960px JPEG when Pillow is available; otherwise passes through."""
    mime = sniff_mime(data)
    if mime is None:
        raise ValueError("unsupported image")
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return data, mime
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        out = io.BytesIO()
        img.save(out, format="JPEG", quality=82, optimize=True)
        return out.getvalue(), "image/jpeg"
    except Exception:
        return data, mime
