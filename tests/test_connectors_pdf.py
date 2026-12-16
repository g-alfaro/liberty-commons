from __future__ import annotations

from collections.abc import Callable

import pytest

from liberty_commons.connectors.pdf import PdfToolMissingError, extract_text, ocr_text

LONG = "texto " * 100


def layer_returning(text: str) -> Callable[[bytes], str]:
    return lambda data: text


def test_text_layer_is_used_when_present() -> None:
    calls: list[bytes] = []

    def ocr(data: bytes) -> str:
        calls.append(data)
        return "ocr"

    text, used = extract_text(b"pdf", allow_ocr=True, layer=layer_returning(LONG), ocr=ocr)
    assert text == LONG.strip() and used is False and calls == []


def test_thin_layer_without_permission_does_not_run_ocr() -> None:
    def ocr(data: bytes) -> str:
        raise AssertionError("OCR must not run")

    text, used = extract_text(b"pdf", allow_ocr=False, layer=layer_returning(" "), ocr=ocr)
    assert (text, used) == ("", False)


def test_thin_layer_with_permission_uses_ocr() -> None:
    text, used = extract_text(
        b"pdf", allow_ocr=True, layer=layer_returning("x"), ocr=lambda data: " recognized \n"
    )
    assert (text, used) == ("recognized", True)


def test_ocr_without_the_extra_says_how_to_install() -> None:
    try:
        import pdf2image  # noqa: F401
        import pytesseract  # noqa: F401
    except ImportError:
        with pytest.raises(PdfToolMissingError, match="liberty-commons"):
            ocr_text(b"pdf")
    else:  # pragma: no cover - only where the extra is installed
        pytest.skip("OCR extra is installed here")
