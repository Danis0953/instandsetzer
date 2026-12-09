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


def _runs(pdf: bytes) -> list[tuple[str, float, float]]:
    """(text, x_links, x_rechts) jedes Textstücks."""
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from app.pdf import R  # Font ist nach render_pdf registriert
    out = []
    page = PdfReader(io.BytesIO(pdf)).pages[0]

    def visit(text, cm, tm, font_dict, font_size):
        if text.strip():
            x = tm[4] * cm[0] + cm[4]
            size = font_size * (tm[0] or 1)
            out.append((text.strip(), x, x + stringWidth(text.strip(), R, size)))
    page.extract_text(visitor_text=visit)
    return out


def test_long_sonstiges_is_fully_printed_inside_page(komplett):
    komplett.grund = ["Sonstige Wartungsarbeiten"]
    komplett.grund_sonstiges = "Ölwechsel am Impulsgeber und Kabelbaum neu verlegt, Plombe erneuert"
    pdf = render_pdf(komplett, Settings())
    text = " ".join(_text(pdf)[0].split())
    assert "Kabelbaum neu verlegt, Plombe erneuert" in text
    assert all(right <= 470 for _, _, right in _runs(pdf))


def test_long_eichtermin_stays_on_its_line(komplett):
    komplett.eichtermin = "KW 3 2027, Eichamt Fellbach, Termin telefonisch vereinbart mit Frau Beispiel"
    pdf = render_pdf(komplett, Settings())
    runs = [r for r in _runs(pdf) if "Fellbach, Termin" in r[0] or "Beispiel" in r[0]]
    assert runs and all(right <= 470 for _, _, right in runs)
    assert "Frau Beispiel" in " ".join(_text(pdf)[0].split())
