"""PDF text extraction, with optional OCR for scanned pages.

Text comes from the PDF's own text layer when it has one (``pdftotext`` from poppler). OCR is
only used when you ask for it **and** the text layer is empty or very thin. OCR needs the
optional extra: ``pip install "liberty-commons[ocr]"`` plus the ``tesseract`` and ``poppler``
programs on the system.
"""

from __future__ import annotations

import importlib
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path

MIN_CHARS = 200


class PdfToolMissingError(RuntimeError):
    """A required program or optional package is not installed."""


def text_layer(data: bytes) -> str:
    """Text stored in the PDF itself, via ``pdftotext``."""
    if shutil.which("pdftotext") is None:
        raise PdfToolMissingError("pdftotext (poppler) is not installed")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "doc.pdf"
        path.write_bytes(data)
        out = subprocess.run(
            ["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True
        )
    return out.stdout.decode("utf-8", "replace")


def ocr_text(data: bytes, language: str = "spa") -> str:
    """Recognize text in the pages with Tesseract. Needs the ``ocr`` extra."""
    try:
        pdf2image = importlib.import_module("pdf2image")
        pytesseract = importlib.import_module("pytesseract")
    except ImportError as exc:
        raise PdfToolMissingError('OCR needs: pip install "liberty-commons[ocr]"') from exc
    pages = pdf2image.convert_from_bytes(data)
    return "\n".join(str(pytesseract.image_to_string(page, lang=language)) for page in pages)


def extract_text(
    data: bytes,
    allow_ocr: bool = False,
    layer: Callable[[bytes], str] = text_layer,
    ocr: Callable[[bytes], str] = ocr_text,
    min_chars: int = MIN_CHARS,
) -> tuple[str, bool]:
    """Return ``(text, used_ocr)``. OCR runs only if allowed and the text layer is thin."""
    text = layer(data).strip()
    if len(text) >= min_chars or not allow_ocr:
        return text, False
    return ocr(data).strip(), True
