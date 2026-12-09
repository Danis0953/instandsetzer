"""Erzeugt einen Beispielbericht nach out/sample.pdf (zum Vergleich mit der Vorlage)."""
import io
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image, ImageDraw  # noqa: E402

from app.models import Bericht, Settings  # noqa: E402
from app.pdf import render_pdf  # noqa: E402


def _sig() -> bytes:
    img = Image.new("RGBA", (300, 80), (255, 255, 255, 0))
    ImageDraw.Draw(img).line([(10, 60), (80, 10), (150, 70), (290, 20)], fill="black", width=4)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


b = Bericht(messgeraeteart="Taxameter", hersteller="Semitron", typ="P6S2", fabrik_nr="2649309", baujahr="2026",
            zulassung="T11204", kennzeichen="S TX 4711", fin="WVWZZZ1KZ8W123456",
            verwender_name="Taxi Muster, Inh. Max Mustermann e.K.", verwender_anschrift="Hauptstraße 12a\n70372 Stuttgart",
            datum=date(2026, 12, 9), kuerzel="DA", grund=["Tarifprogrammierung", "Sonstige Wartungsarbeiten"],
            grund_sonstiges="Plombe erneuert", konstante="5013", programm="T-2026-1", a_eps="1.2", f_eps="3.4",
            verspaetete_eichung=True, sig7_png=_sig(), name7="MUSTERMANN",
            eingriff_relevant=True, messtech_pruefung=True, funktionspruefung=True, kennzeichen_angebracht=True,
            aufbringungsort="Rückseite Taxameter, rechts unten", jahr_eichkennzeichen="26", jahr_kennzeichnung="26",
            sicherungszeichen_ersetzt=True, sicherungszeichen_ort="Impulsgeber-Stecker", sig11_png=_sig(),
            name11="MUSTERMANN", eichtermin="15.01.2027")
out = Path(__file__).resolve().parents[1] / "out" / "sample.pdf"
out.parent.mkdir(exist_ok=True)
out.write_bytes(render_pdf(b, Settings()))
print(out)
