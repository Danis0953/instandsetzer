"""Drucken über SumatraPDF (liegt neben dem Programm) auf dem Windows-Standarddrucker."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


class PrintError(Exception):
    pass


def sumatra_path() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base / "SumatraPDF.exe"


def print_pdf(pdf_path: Path, copies: int = 2) -> None:
    exe = sumatra_path()
    if not exe.exists():
        raise PrintError("Druckprogramm (SumatraPDF.exe) nicht gefunden. Bitte Installation prüfen.")
    cmd = [str(exe), "-print-to-default", "-print-settings", f"{copies}x", "-silent", str(pdf_path)]
    try:
        r = subprocess.run(cmd, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise PrintError(f"Drucken fehlgeschlagen: {e}") from e
    if r.returncode != 0:
        raise PrintError("Drucken fehlgeschlagen. Ist ein Standarddrucker eingerichtet?")
