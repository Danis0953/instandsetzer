"""Startet den Server: im WLAN erreichbar unter http://<PC-IP>:8080"""
from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

import uvicorn

from .api import create_app
from .config import ensure_layout, root


def lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def write_address_file(r: Path, ip: str, port: int) -> Path:
    """Legt die Adresse für Handy/Tablet in Daten\\ADRESSE.txt ab."""
    ensure_layout(r)
    p = r / "Daten" / "ADRESSE.txt"
    p.write_text(f"Instandsetzer im WLAN öffnen:\nhttp://{ip}:{port}\n", encoding="utf-8")
    return p


def main() -> None:
    r = root()
    port = int(os.environ.get("INSTANDSETZER_PORT", "8080"))
    ip = lan_ip()
    write_address_file(r, ip, port)
    if getattr(sys, "frozen", False):  # als Windows-Programm ohne Konsole: Ausgaben in eine Logdatei
        log = open(r / "Daten" / "server.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = log
    print(f"Instandsetzer läuft: http://{ip}:{port}  (Daten in {r})")
    uvicorn.run(create_app(r), host="0.0.0.0", port=port, log_level="warning", log_config=None)


if __name__ == "__main__":
    main()
