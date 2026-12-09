"""Erzeugt die Instandsetzungsbenachrichtigung als PDF im Aufbau der Vorlage V1."""
from __future__ import annotations

import io
from pathlib import Path

from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from .models import GRUENDE, Bericht, Settings

W, H = 484.32, 762.72
_FONT_DIR = Path(__file__).parent / "fonts"
R, B = "DejaVu", "DejaVu-Bold"
_registered = False

TEXT_7 = ("Der Verwender bestätigt, dass bei der zuständigen Eichbehörde ein Antrag zur Eichung des Messgerätes "
          "mindestens 10 Wochen vor Ablauf der Eichfrist gestellt wurde oder die Weiterverwendung des Messgeräts "
          "durch die Eichbehörde bei einem verspäteten Eichantrag (weniger als 10 Wochen vor Ablauf der Eichfrist) "
          "gestattet wurde und daher das Messgerät nach § 38 MessEG einem geeichten gleichgestellt ist.")


def _fonts() -> None:
    global _registered
    if not _registered:
        pdfmetrics.registerFont(TTFont(R, str(_FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont(B, str(_FONT_DIR / "DejaVuSans-Bold.ttf")))
        _registered = True


class _Page:
    """Koordinaten von oben (wie in der Vorlage gemessen), in Punkt."""

    def __init__(self, c: canvas.Canvas):
        self.c = c

    def text(self, x, y, s, size=8, bold=False):
        self.c.setFont(B if bold else R, size)
        self.c.drawString(x, H - y, s or "")

    def fit(self, x, y, s, width, size=9, bold=False):
        """Schreibt einzeilig; verkleinert die Schrift bis 5 pt, kürzt danach mit „…“."""
        font = B if bold else R
        s = s or ""
        while size > 5 and pdfmetrics.stringWidth(s, font, size) > width:
            size -= 0.5
        if pdfmetrics.stringWidth(s, font, size) > width:
            while s and pdfmetrics.stringWidth(s + "…", font, size) > width:
                s = s[:-1]
            s += "…"
        self.text(x, y, s, size, bold)

    def fit_lines(self, x, y, s, width, max_lines, size=8, gap=None):
        """Bricht um (höchstens max_lines Zeilen) und verkleinert dafür die Schrift; Rest wird gekürzt."""
        s = s or ""
        while True:
            lines = simpleSplit(s, R, size, width) or [""]
            if len(lines) <= max_lines or size <= 5:
                break
            size -= 0.5
        if len(lines) > max_lines:
            lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
        g = gap or size + 1.5
        for i, ln in enumerate(lines):
            self.fit(x, y + i * g, ln, width, size)

    def line(self, x1, y, x2, width=0.5):
        self.c.setLineWidth(width)
        self.c.line(x1, H - y, x2, H - y)

    def box(self, x, y, checked, size=6.5):
        self.c.setLineWidth(0.6)
        self.c.rect(x, H - y - 1, size, size)
        if checked:
            self.c.setFont(B, size + 1)
            self.c.drawCentredString(x + size / 2, H - y, "X")

    def image(self, png: bytes | None, x, y, w, h):
        if png:
            self.c.drawImage(ImageReader(io.BytesIO(png)), x, H - y, w, h, mask="auto", preserveAspectRatio=True)


def _yn(p: _Page, y, label, value: bool | None, lx=34):
    p.text(lx, y, label, 8)
    p.box(243, y, value is True)
    p.text(260, y, "ja", 8)
    p.box(344, y, value is False)
    p.text(360, y, "nein", 8)


def render_pdf(b: Bericht, s: Settings) -> bytes:
    _fonts()
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle("Instandsetzungsbenachrichtigung")
    p = _Page(c)

    # Kopf
    p.text(7, 14, "Absender", 7.5)
    p.text(7, 22, "Instandsetzerbetrieb:", 7.5)
    for i, y in enumerate((22, 40, 58)):
        p.fit(112, y, s.absender[i] if i < len(s.absender) else "", 210, 9.5)
        p.line(112, y + 3, 325)
    p.text(7, 80, "Zuständige Behörde:", 7.5)
    for i, y in enumerate((82, 100, 118)):
        p.fit(112, y, s.behoerde[i] if i < len(s.behoerde) else "", 210, 9.5)
        p.line(112, y + 3, 325)

    # Dreieck mit Kennung / Nummer / Datum-Kürzel
    c.setLineWidth(0.8)
    path = c.beginPath()
    path.moveTo(445, H - 4)
    path.lineTo(406, H - 66)
    path.lineTo(484 - 2, H - 66)
    path.close()
    c.drawPath(path)
    p.text(350, 19, "Kennung", 7.5)
    p.text(350, 37, "Nummer", 7.5)
    p.text(340, 55, "Datum - Kürzel", 7.5)
    c.setFont(R, 9)
    c.drawCentredString(445, H - 24, s.kennung)
    c.line(428, H - 27, 462, H - 27)
    c.drawCentredString(445, H - 41, s.nummer)
    c.line(418, H - 45, 472, H - 45)
    c.setFont(R, 6.5)
    c.drawCentredString(445, H - 58, f"{b.datum.strftime('%d.%m.%y')} - {b.kuerzel}")
    c.setLineWidth(0.6)
    c.line(413, H - 73, 380, H - 148)

    p.text(7, 138, "Instandsetzungsbenachrichtigung (gem. § 55 MessEV)", 11, bold=True)

    # 1 + 2
    p.text(8, 158, "1.", 8.5, True); p.text(34, 158, "Messgeräteart:", 8.5, True)
    p.fit(116, 157, b.messgeraeteart, 116); p.line(115, 160, 234)
    p.text(8, 180, "2.", 8.5, True); p.text(34, 180, "Hersteller:", 8.5, True)
    rows2 = [(180, "", b.hersteller), (192, "Typ", b.typ), (205, "Fabrik-Nr.:", b.fabrik_nr), (218, "Baujahr", b.baujahr)]
    for y, label, val in rows2:
        if label:
            p.text(34, y, label, 8)
        p.fit(116, y - 1, val, 116); p.line(115, y + 2, 234)
    p.text(34, 231, "Zulassung / Baumusterprüfbescheinigung:", 8)
    p.fit(36, 244, b.zulassung, 196); p.line(28, 247, 234)
    p.text(34, 256, "Kfz-Kennzeichen:", 8); p.fit(116, 255, b.kennzeichen, 116); p.line(115, 258, 234)
    p.text(34, 269, "FIN:", 8); p.fit(116, 268, b.fin, 116); p.line(115, 271, 234)
    p.text(34, 277, "(bei mobilen Messgeräten z. B. Taxameter, Straßentankwagen)", 5.5)

    # 3 Verwender
    p.text(8, 290, "3.", 8.5, True); p.text(34, 290, "Verwender:", 8.5, True)
    lines: list[str] = []
    size = 9
    while True:
        lines = []
        for part in [b.verwender_name] + (b.verwender_anschrift or "").splitlines():
            lines += simpleSplit(part, R, size, 204) if part else []
        if len(lines) <= 3 or size <= 6:
            break
        size -= 0.5
    if len(lines) > 3:  # zu lang: auf drei Zeilen zusammenfassen
        lines = lines[:2] + [" ".join(lines[2:])]
    for i, y in enumerate((311, 329, 347)):
        if i < len(lines):
            p.fit(30, y - 3, lines[i], 204, size)
        p.line(28, y, 234)

    # 4
    p.text(242, 152, "4.", 8.5, True)
    p.text(260, 152, "Datum der Instandsetzung:", 8, True)
    p.text(260, 164, "Namenskürzel:", 8, True)
    p.text(394, 151, b.datum.strftime("%d.%m.%Y"), 9); p.line(392, 154, 468)
    p.text(394, 163, b.kuerzel, 9); p.line(392, 166, 468)

    # 5 Grund
    p.text(242, 180, "5.", 8.5, True); p.text(260, 180, "Grund der Instandsetzung:", 8.5, True)
    for g, y in zip(GRUENDE, (192, 204, 216, 229, 241, 253)):
        p.box(268, y, g in b.grund)
        p.text(285, y, g, 7)
    p.line(390, 254, 468)
    if pdfmetrics.stringWidth(b.grund_sonstiges or "", R, 6.5) <= 76:
        p.fit(392, 252, b.grund_sonstiges, 76, 7)
    else:  # längerer Text: unter der Liste, bis zu zwei Zeilen
        p.fit_lines(285, 264, b.grund_sonstiges, 183, 2, 7)

    # 6
    p.text(242, 290, "6.", 8.5, True)
    for (label, val), y in zip([("Konstante", b.konstante), ("Programm", b.programm),
                                ("A-EPS", b.a_eps), ("F-EPS", b.f_eps)], (288, 300, 311, 323)):
        p.text(267, y, label, 7.5)
        p.fit(318, y - 1, val, 56, 8.5); p.line(316, y + 1, 376)

    # 7
    p.text(8, 361, "7.", 8.5, True)
    p.text(34, 361, "Bestätigung einer verspäteten Eichung nach § 38 MessEG – nur für Messgeräte außerhalb der", 8, True)
    p.text(34, 371, "ursprünglichen Eichfrist", 8, True)
    for i, ln in enumerate(simpleSplit(TEXT_7, R, 7.3, 430)):
        p.text(34, 381 + i * 9, ln, 7.3)
    if b.verspaetete_eichung:
        p.image(b.sig7_png, 40, 443, 180, 28)
        p.fit(258, 441, b.name7, 208, 9)
    p.line(28, 444, 234); p.line(255, 444, 468)
    p.text(34, 451, "Unterschrift des Messgeräteverwenders", 5.5)
    p.text(258, 451, "Name in Druckbuchstaben", 5.5)

    # 8, 9
    p.text(8, 465, "8.", 8.5, True); p.text(34, 465, "Erläuterung zur Instandsetzungsmaßnahme:", 8.5, True)
    _yn(p, 476, "Art des Eingriffs: Eingriff messtechnisch relevant", b.eingriff_relevant)
    p.text(8, 515, "9.", 8.5, True); p.text(34, 515, "Prüfungen:", 8.5, True)
    _yn(p, 525, "Messtechnische Prüfung durchgeführt", b.messtech_pruefung)
    _yn(p, 536, "Funktionsprüfung durchgeführt", b.funktionspruefung)

    # 10 Kennzeichnung
    p.text(8, 556, "10.", 8.5, True); p.text(34, 556, "Kennzeichnung:", 8.5, True)
    p.box(36, 565, b.kennzeichen_angebracht)
    p.text(56, 565, "Instandsetzerkennzeichen wurde angebracht", 8)
    p.text(260, 567, "Jahresangabe im Eichkennzeichen:", 8)
    cx, cy = 424, H - 566
    c.setLineWidth(0.8)
    d = c.beginPath(); d.moveTo(cx, cy + 15); d.lineTo(cx + 15, cy); d.lineTo(cx, cy - 15); d.lineTo(cx - 15, cy); d.close()
    c.drawPath(d)
    c.setFont(R, 9); c.drawCentredString(cx, cy - 3, b.jahr_eichkennzeichen or "")
    p.text(34, 588, "Aufbringungsort:", 8)
    for y in (603, 618):
        p.line(28, y, 234)
    p.fit_lines(30, 600, b.aufbringungsort, 204, 2, 8.5, 15)
    p.text(260, 590, "Jahr der Kennzeichnung und Kennnummer KBS:", 8)
    c.setLineWidth(1.2); c.rect(360, H - 611, 50, 13)
    p.text(363, 608, "DE-M" + (b.jahr_kennzeichnung or ""), 8.5, True)
    p.fit(414, 608, s.kbs if b.kennzeichen_angebracht else "", 54, 8.5)
    p.line(413, 610, 468)
    p.box(36, 632, b.sicherungszeichen_ersetzt)
    p.text(56, 632, "Sicherungszeichen wurde durch Sicherungszeichen des Instandsetzers ersetzt an", 8)
    for y in (650, 662):
        p.line(28, y, 468)
    p.fit_lines(30, 647, b.sicherungszeichen_ort, 436, 2, 8.5, 12)

    # 11
    p.text(8, 676, "11.", 8.5, True)
    p.text(34, 676, "Der Instandsetzer hat mich als Verwender bzw. Beauftragter des Verwenders über die rechtlichen", 8, True)
    p.text(34, 686, "Bestimmungen zur Stellung eines Eichantrages zum Fortbestehen der Eichfrist belehrt.", 8, True)
    p.image(b.sig11_png, 90, 714, 140, 26)
    p.text(30, 712, b.datum.strftime("%d.%m.%Y"), 8)
    p.fit(260, 712, b.name11, 206, 9)
    p.line(28, 715, 238); p.line(260, 715, 468)
    p.text(34, 721, "Datum, Unterschrift des Messgeräteverwenders", 5.5)
    p.text(266, 721, "Name in Druckbuchstaben", 5.5)
    p.text(34, 745, "Vereinbarter Eichtermin:", 8.5, True)
    p.line(144, 747, 234)
    p.fit_lines(146, 744, b.eichtermin, 320, 2, 9)

    c.showPage()
    c.save()
    return buf.getvalue()
