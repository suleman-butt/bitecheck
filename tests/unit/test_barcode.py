import pytest

from app.barcode import gs1_check_digit, validate_barcode
from app.errors import ErrorCode, InvalidBarcodeError


@pytest.mark.parametrize(
    "barcode",
    ["4006381333931", "96385074", "036000291452", "00012345600012"],
)
def test_ac_10_1_valid_barcodes(barcode: str) -> None:
    assert validate_barcode(barcode) == barcode


@pytest.mark.parametrize(
    ("barcode", "reason"),
    [
        ("4006381333932", "invalid check digit"),
        ("96385075", "invalid check digit"),
        ("12345", "8, 12, 13 or 14 digits"),
        ("40063813339AB", "digits only"),
    ],
)
def test_ac_10_1_invalid_barcodes(barcode: str, reason: str) -> None:
    with pytest.raises(InvalidBarcodeError) as exc_info:
        validate_barcode(barcode)
    assert reason in exc_info.value.message
    assert exc_info.value.code == ErrorCode.INVALID_BARCODE
    assert exc_info.value.status_code == 400


def test_ac_10_1_invalid_check_digit_message_matches_spec() -> None:
    with pytest.raises(InvalidBarcodeError) as exc_info:
        validate_barcode("4006381333932")
    assert exc_info.value.message == "Barcode '4006381333932' has an invalid check digit."


def test_surrounding_whitespace_is_removed() -> None:
    assert validate_barcode("  96385074\n") == "96385074"


@pytest.mark.parametrize("barcode", ["", "   ", "9638 5074", "-96385074", "٩٦٣٨٥٠٧٤"])
def test_non_digit_input_is_rejected(barcode: str) -> None:
    with pytest.raises(InvalidBarcodeError, match="digits only"):
        validate_barcode(barcode)


@pytest.mark.parametrize("length", [7, 9, 10, 11, 15])
def test_other_lengths_are_rejected(length: int) -> None:
    with pytest.raises(InvalidBarcodeError, match="8, 12, 13 or 14 digits"):
        validate_barcode("0" * length)


@pytest.mark.parametrize(
    ("body", "check_digit"),
    [("400638133393", 1), ("9638507", 4), ("03600029145", 2), ("0001234560001", 2), ("0", 0)],
)
def test_gs1_check_digit(body: str, check_digit: int) -> None:
    assert gs1_check_digit(body) == check_digit
