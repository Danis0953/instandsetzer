"""Startet den Server: im WLAN erreichbar unter http://<PC-IP>:8080"""
from __future__ import annotations

import os
import socket

import uvicorn

from .api import create_app
from .config import root


def lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def main() -> None:
    port = int(os.environ.get("INSTANDSETZER_PORT", "8080"))
    print(f"Instandsetzer läuft: http://{lan_ip()}:{port}  (Daten in {root()})")
    uvicorn.run(create_app(root()), host="0.0.0.0", port=port, log_level="warning")


if __name__ == "__main__":
    main()
