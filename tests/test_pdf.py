import io

from pypdf import PdfReader

from app.models import Settings
from app.pdf import render_pdf


def _text(pdf: bytes) -> tuple[str, PdfReader]:
    r = PdfReader(io.BytesIO(pdf))
    return "\n".join(p.extract_text() for p in r.pages), r


def test_pdf_contains_header_and_fields(komplett):
    komplett.grund = ["Taxametertausch"]
    text, r = _text(render_pdf(komplett, Settings()))
    assert len(r.pages) == 1
    assert "Instandsetzungsbenachrichtigung (gem. § 55 MessEV)" in text
    assert "Taxi Auto Zentrale Stuttgart" in text and "Eichamt Fellbach" in text
    assert "BW" in text and "489" in text
    assert "SB1ZB3AEX0E194802" in text
    assert "FR AK870" in text
    assert "Taxametertausch" in text
    assert "DA" in text and "09.12.2026" in text


def test_checked_boxes_marked(komplett):
    komplett.grund = ["Taxametertausch"]
    text, _ = _text(render_pdf(komplett, Settings()))
    # angekreuzte Kästchen tragen ein X; nicht angekreuzte nicht
    assert text.count("X") >= 4  # 1 Grund + 8 ja + 9 ja + 9 ja


def test_pdf_umlauts_and_long_address(komplett):
    komplett.verwender_name = "Müller-Lüdenscheidt Straße Taxibetrieb " * 3
    komplett.verwender_anschrift = "Große Längenstraße 123b\n70372 Stuttgart-Bad Cannstatt"
    text, r = _text(render_pdf(komplett, Settings()))
    assert len(r.pages) == 1
    assert "Müller-Lüdenscheidt" in text and "Große Längenstraße" in text


def test_signature_embedded(komplett):
    _, r = _text(render_pdf(komplett, Settings()))
    assert len(r.pages[0].images) >= 1


def test_kbs_from_settings(komplett):
    komplett.kennzeichen_angebracht = True
    komplett.jahr_kennzeichnung = "26"
    text, _ = _text(render_pdf(komplett, Settings()))
    assert "DE-M" in text and "BW 489" in text
