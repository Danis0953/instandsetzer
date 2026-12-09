from datetime import date

import pytest

from app.models import Bericht

def _png() -> bytes:
    import io
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (300, 80), (255, 255, 255, 0))
    ImageDraw.Draw(img).line([(10, 60), (80, 10), (150, 70), (290, 20)], fill="black", width=4)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


PNG_SIG = _png()


@pytest.fixture
def komplett() -> Bericht:
    return Bericht(
        messgeraeteart="Taxameter", hersteller="Semitron", typ="P6S2", fabrik_nr="2649309",
        baujahr="2026", zulassung="T11204", kennzeichen="FR AK870", fin="SB1ZB3AEX0E194802",
        verwender_name="Taxi - Kern, Inh. Samih FOUANI e.K.",
        verwender_anschrift="Hans-Bunte-Str. 9\n79108 Freiburg im Breisgau",
        datum=date(2026, 12, 9), kuerzel="DA", grund=["Tarifprogrammierung"],
        konstante="5013", eingriff_relevant=True, messtech_pruefung=True, funktionspruefung=True,
        sig11_png=PNG_SIG, name11="FOUANI",
    )
