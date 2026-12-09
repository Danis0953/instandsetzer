# Instandsetzer

Digitale Instandsetzungsbenachrichtigung (gem. § 55 MessEV) für die Werkstatt: Fotos von Fahrzeugschein und
Typenschild werden offline ausgelesen, die Arbeit wird eingetragen, der Kunde unterschreibt am Tablet, und am Ende
wird gedruckt oder die PDF per E-Mail ans Eichamt geschickt.

Konzept: `docs/superpowers/specs/2026-12-09-instandsetzungsbericht-design.md`

Installation auf dem Werkstatt-PC: [`packaging/README-Installation.md`](packaging/README-Installation.md)

Entwicklung: `pip install -e ".[dev]"`, Tests: `pytest`, Start: `python -m app.main` (Daten-Ordner über `INSTANDSETZER_ROOT`).
