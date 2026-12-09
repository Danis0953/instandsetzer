"""Pflichtfeld-Prüfung vor dem Abschließen."""
from __future__ import annotations

import re

from .models import Bericht

_FIN = re.compile(r"[A-HJ-NPR-Z0-9]{17}")

LABELS = {
    "messgeraeteart": "Messgeräteart", "hersteller": "Hersteller", "typ": "Typ", "fabrik_nr": "Fabrik-Nr.",
    "baujahr": "Baujahr", "zulassung": "Zulassung / Baumusterprüfbescheinigung",
    "kennzeichen": "Kfz-Kennzeichen", "fin": "FIN", "verwender_name": "Verwender (Name)",
    "verwender_anschrift": "Verwender (Anschrift)", "datum": "Datum", "kuerzel": "Namenskürzel",
    "grund": "Grund der Instandsetzung", "grund_sonstiges": "Sonstige Wartungsarbeiten (Text)",
    "konstante": "Konstante", "programm": "Programm",
    "eingriff_relevant": "Eingriff messtechnisch relevant", "messtech_pruefung": "Messtechnische Prüfung",
    "funktionspruefung": "Funktionsprüfung", "sig7_png": "Unterschrift Punkt 7", "name7": "Name Punkt 7",
    "sig11_png": "Unterschrift Punkt 11", "fin_format": "FIN hat nicht 17 gültige Zeichen", "name11": "Name Punkt 11", "eichtermin": "Vereinbarter Eichtermin",
}

_REQUIRED_TEXT = ["messgeraeteart", "hersteller", "typ", "fabrik_nr", "kennzeichen", "fin",
                  "verwender_name", "verwender_anschrift", "kuerzel", "name11"]
_REQUIRED_ANSWER = ["eingriff_relevant", "messtech_pruefung", "funktionspruefung"]
_OPTIONAL_HINT = ["baujahr", "zulassung", "konstante", "programm", "eichtermin"]


def _empty(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def validate(b: Bericht) -> tuple[list[str], list[str]]:
    errors: list[str] = [f for f in _REQUIRED_TEXT if _empty(getattr(b, f))]
    if b.datum is None:
        errors.append("datum")
    if not b.grund:
        errors.append("grund")
    errors += [f for f in _REQUIRED_ANSWER if getattr(b, f) is None]
    if not b.sig11_png:
        errors.append("sig11_png")
    if b.verspaetete_eichung:
        if not b.sig7_png:
            errors.append("sig7_png")
        if _empty(b.name7):
            errors.append("name7")

    warnings = [f for f in _OPTIONAL_HINT if _empty(getattr(b, f))]
    if not _empty(b.fin) and not _FIN.fullmatch(b.fin.strip().upper()):
        warnings.append("fin_format")
    warnings += [f for f in b.unsicher if f not in warnings and f not in errors]
    if "Sonstige Wartungsarbeiten" in b.grund and _empty(b.grund_sonstiges):
        warnings.append("grund_sonstiges")
    return errors, warnings
