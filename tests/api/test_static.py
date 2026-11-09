import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

STATIC = Path(__file__).parent.parent.parent / "app" / "static"
DISCLAIMER = (
    "Information from Open Food Facts, a community database. It can be incomplete or out "
    "of date. Always check the packaging. This is not medical advice."
)


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.scripts: list[dict[str, str | None]] = []
        self.inline_script_bodies: list[str] = []
        self.style_attributes: list[str] = []
        self.style_elements = 0
        self.event_handler_attributes: list[str] = []
        self.labels_for: set[str] = set()
        self.inputs: list[str] = []
        self._in_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if attributes.get("id"):
            self.ids.add(attributes["id"])
        if "style" in attributes:
            self.style_attributes.append(tag)
        self.event_handler_attributes += [name for name in attributes if name.startswith("on")]
        if tag == "script":
            self.scripts.append(attributes)
            self._in_script = True
        if tag == "style":
            self.style_elements += 1
        if tag == "label" and attributes.get("for"):
            self.labels_for.add(attributes["for"])
        if tag == "input":
            self.inputs.append(attributes.get("id") or "")

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self._in_script = False

    def handle_data(self, data: str) -> None:
        if self._in_script and data.strip():
            self.inline_script_bodies.append(data)


@pytest.fixture
def page(client: TestClient) -> _PageParser:
    parser = _PageParser()
    parser.feed(client.get("/").text)
    return parser


def test_ac_14_1_index_has_scan_button_and_barcode_input(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    parser = _PageParser()
    parser.feed(response.text)
    assert {"scan-button", "barcode-input"} <= parser.ids


def test_ac_14_2_vendored_scanner_library_is_served(client: TestClient) -> None:
    response = client.get("/static/vendor/html5-qrcode.min.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]
    assert "Html5Qrcode" in response.text


@pytest.mark.parametrize(
    ("path", "content_type"),
    [("/static/app.js", "javascript"), ("/static/styles.css", "text/css")],
)
def test_page_assets_are_served(client: TestClient, path: str, content_type: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert content_type in response.headers["content-type"]


def test_fr_08_no_inline_scripts_styles_or_handlers(page: _PageParser) -> None:
    assert page.inline_script_bodies == []
    assert page.style_attributes == []
    assert page.style_elements == 0
    assert page.event_handler_attributes == []


def test_fr_14_scripts_are_local_only(page: _PageParser) -> None:
    sources = [script.get("src") for script in page.scripts]
    assert sources == ["/static/vendor/html5-qrcode.min.js", "/static/app.js"]


def test_fr_14_every_input_has_a_label(page: _PageParser) -> None:
    assert page.inputs
    assert set(page.inputs) <= page.labels_for


def test_fr_13_page_has_required_sections(page: _PageParser) -> None:
    required = {
        "allergen-chips",
        "scan-button",
        "barcode-input",
        "camera-message",
        "message",
        "result",
        "verdict",
        "nutriscore",
        "diet",
        "allergen-results",
        "ingredients",
        "source-link",
        "app-version",
    }
    assert required <= page.ids


def test_7_3_disclaimer_and_attribution_are_on_the_page(client: TestClient) -> None:
    html = client.get("/").text
    assert DISCLAIMER in html
    assert "Data: Open Food Facts (ODbL)" in html
    assert "Check before you bite" in html


@pytest.mark.parametrize("name", ["index.html", "app.js"])
def test_7_3_never_says_safe_or_allergen_free(name: str) -> None:
    text = (STATIC / name).read_text(encoding="utf-8").lower()
    assert not re.search(r"\bsafe\b", text)
    assert "allergen-free" not in text
    assert "allergen free" not in text


def test_9_ui_texts_match_spec() -> None:
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    for text in [
        "This doesn't look like a valid barcode. Please check the digits.",
        "Product not found in Open Food Facts.",
        "Add it to Open Food Facts",
        "The product database is busy or unavailable. Please try again in a moment.",
        "Camera scanning needs HTTPS. You can type the barcode instead.",
        "Select your allergens above to get a check.",
        "Contains: ",
        "May contain traces of: ",
        "None of your selected allergens are listed",
        "Not enough data to check this product",
        "Nutri-Score not available",
        "bitecheck.allergens",
    ]:
        assert text in script or text in (STATIC / "index.html").read_text(encoding="utf-8")


def test_fr_14_no_external_urls_in_scripts_except_off() -> None:
    script = (STATIC / "app.js").read_text(encoding="utf-8")
    assert re.findall(r"https?://[^\s\"'`]+", script) == []
