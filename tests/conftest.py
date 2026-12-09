from datetime import date

import pytest

from app.models import Bericht

PNG_1PX = (b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
           b"\x00\x00\x00\rIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82")


@pytest.fixture
def komplett() -> Bericht:
    return Bericht(
        messgeraeteart="Taxameter", hersteller="Semitron", typ="P6S2", fabrik_nr="2649309",
        baujahr="2026", zulassung="T11204", kennzeichen="FR AK870", fin="SB1ZB3AEX0E194802",
        verwender_name="Taxi - Kern, Inh. Samih FOUANI e.K.",
        verwender_anschrift="Hans-Bunte-Str. 9\n79108 Freiburg im Breisgau",
        datum=date(2026, 12, 9), kuerzel="DA", grund=["Tarifprogrammierung"],
        konstante="5013", eingriff_relevant=True, messtech_pruefung=True, funktionspruefung=True,
        sig11_png=PNG_1PX, name11="FOUANI",
    )
