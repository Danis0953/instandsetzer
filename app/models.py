"""Datenklassen für Einstellungen und Berichte."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

GRUENDE = [
    "Taxametertausch",
    "Tarifprogrammierung",
    "Gerätekonstante eingestellt",
    "Impulsgeber getauscht",
    "Zeit/Datum korrigiert",
    "Sonstige Wartungsarbeiten",
]

MESSGERAETEARTEN = ["Taxameter", "Wegstreckenzähler"]


@dataclass
class Settings:
    absender: list[str] = field(default_factory=lambda: [
        "Taxi Auto Zentrale Stuttgart", "Karlsbader Str. 42", "70372 Stuttgart"])
    behoerde: list[str] = field(default_factory=lambda: [
        "Eichamt Fellbach", "Stuttgarter Str. 86", "70376 Stuttgart"])
    kennung: str = "BW"
    nummer: str = "489"
    kbs: str = "BW 489"
    eichamt_email: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_starttls: bool = True
    absender_email: str = ""
    tesseract_cmd: str = ""
    mitarbeiter: list[dict] = field(default_factory=list)


@dataclass
class Bericht:
    id: int | None = None
    nr: int | None = None
    status: str = "entwurf"  # "entwurf" | "abgeschlossen"
    version: int = 0  # steigt bei jedem Speichern (Schutz gegen Überschreiben von zwei Geräten)
    # 1-3 Messgerät, Fahrzeug, Verwender
    messgeraeteart: str = ""
    hersteller: str = ""
    typ: str = ""
    fabrik_nr: str = ""
    baujahr: str = ""
    zulassung: str = ""
    kennzeichen: str = ""
    fin: str = ""
    verwender_name: str = ""
    verwender_anschrift: str = ""
    # 4
    datum: date = field(default_factory=date.today)
    kuerzel: str = ""
    # 5
    grund: list[str] = field(default_factory=list)
    grund_sonstiges: str = ""
    # 6
    konstante: str = ""
    programm: str = ""
    a_eps: str = ""
    f_eps: str = ""
    # 7
    verspaetete_eichung: bool = False
    sig7_png: bytes | None = None
    name7: str = ""
    # 8, 9
    eingriff_relevant: bool | None = None
    messtech_pruefung: bool | None = None
    funktionspruefung: bool | None = None
    # 10
    kennzeichen_angebracht: bool = False
    aufbringungsort: str = ""
    jahr_eichkennzeichen: str = ""
    jahr_kennzeichnung: str = ""
    sicherungszeichen_ersetzt: bool = False
    sicherungszeichen_ort: str = ""
    # 11
    sig11_png: bytes | None = None
    name11: str = ""
    eichtermin: str = ""
    kunde_email: str = ""
    pdf_path: str = ""
    unsicher: list[str] = field(default_factory=list)
    gesendet_eichamt: str = ""  # Zeitpunkt des Versands (ISO), leer = noch nicht gesendet
    gesendet_kunde: str = ""  # von der Texterkennung unsicher gelesene Felder
