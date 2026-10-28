"""GS1 barcode validation for EAN-8, UPC-A, EAN-13 and GTIN-14 (SPEC-01 §6). Pure."""

import re

from app.errors import InvalidBarcodeError

VALID_LENGTHS = frozenset({8, 12, 13, 14})
_ASCII_DIGITS = re.compile(r"^[0-9]+$")


def gs1_check_digit(body: str) -> int:
    """Check digit for `body` (the barcode without its last digit).

    From the rightmost digit leftwards, weights alternate 3, 1, 3, 1, ...
    """
    total = sum(int(digit) * (3 if i % 2 == 0 else 1) for i, digit in enumerate(reversed(body)))
    return (10 - total % 10) % 10


def validate_barcode(raw: str) -> str:
    """Return the barcode without surrounding whitespace, or raise InvalidBarcodeError."""
    barcode = raw.strip()
    # A regex instead of str.isdigit(), which also accepts non-ASCII digits like "٣".
    if not _ASCII_DIGITS.match(barcode):
        raise InvalidBarcodeError(f"Barcode '{barcode}' must contain digits only.")
    if len(barcode) not in VALID_LENGTHS:
        raise InvalidBarcodeError(f"Barcode '{barcode}' must have 8, 12, 13 or 14 digits.")
    if gs1_check_digit(barcode[:-1]) != int(barcode[-1]):
        raise InvalidBarcodeError(f"Barcode '{barcode}' has an invalid check digit.")
    return barcode
