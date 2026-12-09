"""Ablage-Ordner und Einstellungen. Alles liegt unter einem Wurzelordner."""
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, fields
from datetime import date
from pathlib import Path

from .models import Settings

DEFAULT_ROOT = r"C:\Instandsetzer"


def root() -> Path:
    return Path(os.environ.get("INSTANDSETZER_ROOT", DEFAULT_ROOT))


def ensure_layout(root: Path) -> None:
    for d in ("Berichte", "Fotos", "Daten"):
        (root / d).mkdir(parents=True, exist_ok=True)


def _settings_file(root: Path) -> Path:
    return root / "Daten" / "einstellungen.json"


def load_settings(root: Path) -> Settings:
    f = _settings_file(root)
    if not f.exists():
        return Settings()
    data = json.loads(f.read_text(encoding="utf-8"))
    known = {fl.name for fl in fields(Settings)}
    return Settings(**{k: v for k, v in data.items() if k in known})


def save_settings(root: Path, s: Settings) -> None:
    ensure_layout(root)
    f = _settings_file(root)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(asdict(s), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(f)


def _safe_kennzeichen(kz: str) -> str:
    kz = re.sub(r"[\s]+", "-", kz.strip().upper())
    kz = re.sub(r"[^A-Z0-9ÄÖÜ-]", "", kz)
    return re.sub(r"-+", "-", kz).strip("-") or "OHNE-KZ"


def report_pdf_path(root: Path, datum: date, kennzeichen: str, nr: int) -> Path:
    name = f"{datum.isoformat()}_{_safe_kennzeichen(kennzeichen)}_Nr{nr:04d}.pdf"
    return root / "Berichte" / f"{datum.year:04d}" / f"{datum.month:02d}" / name


def photo_dir(root: Path, datum: date, bericht_id: int) -> Path:
    return root / "Fotos" / f"{datum.year:04d}" / f"{datum.month:02d}" / str(bericht_id)
