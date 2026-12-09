"""SQLite-Ablage für Berichte. Ein Bericht wird als Zeile mit JSON-Daten gespeichert."""
from __future__ import annotations

import base64
import json
import re
import sqlite3
from dataclasses import asdict, fields
from datetime import date
from pathlib import Path

from .config import ensure_layout
from .models import Bericht

SEED_DEVICES = [("Semitron", "P6S2"), ("", "WSZ-07")]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS bericht (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nr INTEGER UNIQUE,
  status TEXT NOT NULL,
  kz_norm TEXT NOT NULL,
  hersteller TEXT, typ TEXT,
  daten TEXT NOT NULL,
  version INTEGER NOT NULL DEFAULT 1,
  geaendert TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_bericht_kz ON bericht(kz_norm);
"""


class AlreadyFinalized(Exception):
    pass


class NotFound(Exception):
    pass


class StaleVersion(Exception):
    pass


def connect(root: Path) -> sqlite3.Connection:
    ensure_layout(root)
    conn = sqlite3.connect(root / "Daten" / "instandsetzer.db", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(bericht)")}
    if "version" not in cols:
        conn.execute("ALTER TABLE bericht ADD COLUMN version INTEGER NOT NULL DEFAULT 1")
    return conn


def norm_kennzeichen(kz: str) -> str:
    return re.sub(r"[^A-Z0-9ÄÖÜ]", "", (kz or "").upper())


def _encode(b: Bericht) -> str:
    d = asdict(b)
    d["datum"] = b.datum.isoformat()
    for k in ("sig7_png", "sig11_png"):
        d[k] = base64.b64encode(d[k]).decode() if d[k] else None
    for k in ("id", "nr", "status", "version"):
        d.pop(k)
    return json.dumps(d, ensure_ascii=False)


def _decode(row: sqlite3.Row) -> Bericht:
    d = json.loads(row["daten"])
    d["datum"] = date.fromisoformat(d["datum"])
    for k in ("sig7_png", "sig11_png"):
        d[k] = base64.b64decode(d[k]) if d.get(k) else None
    known = {f.name for f in fields(Bericht)}
    b = Bericht(**{k: v for k, v in d.items() if k in known})
    b.id, b.nr, b.status, b.version = row["id"], row["nr"], row["status"], row["version"]
    return b


def get(conn: sqlite3.Connection, id: int) -> Bericht:
    row = conn.execute("SELECT * FROM bericht WHERE id=?", (id,)).fetchone()
    if row is None:
        raise NotFound(id)
    return _decode(row)


def save_draft(conn: sqlite3.Connection, b: Bericht, expected_version: int | None = None) -> Bericht:
    with conn:
        if b.id is None:
            cur = conn.execute(
                "INSERT INTO bericht(status, kz_norm, hersteller, typ, daten) VALUES ('entwurf',?,?,?,?)",
                (norm_kennzeichen(b.kennzeichen), b.hersteller, b.typ, _encode(b)))
            return get(conn, cur.lastrowid)
        cur = conn.execute(
            "UPDATE bericht SET kz_norm=?, hersteller=?, typ=?, daten=?, version=version+1, "
            "geaendert=CURRENT_TIMESTAMP WHERE id=? AND status='entwurf' AND (? IS NULL OR version=?)",
            (norm_kennzeichen(b.kennzeichen), b.hersteller, b.typ, _encode(b), b.id,
             expected_version, expected_version))
        if cur.rowcount == 0:
            current = get(conn, b.id)  # raises NotFound if missing
            if current.status != "entwurf":
                raise AlreadyFinalized(b.id)
            raise StaleVersion(b.id)
    return get(conn, b.id)


def finalize(conn: sqlite3.Connection, id: int, pdf_path: str) -> Bericht:
    with conn:
        b = get(conn, id)
        if b.status != "entwurf":
            raise AlreadyFinalized(id)
        nr = conn.execute("SELECT COALESCE(MAX(nr), 0) + 1 FROM bericht").fetchone()[0]
        b.pdf_path = pdf_path
        conn.execute("UPDATE bericht SET status='abgeschlossen', nr=?, daten=? WHERE id=? AND status='entwurf'",
                     (nr, _encode(b), id))
    return get(conn, id)


def mark_sent(conn: sqlite3.Connection, id: int, an: str, zeitpunkt: str) -> Bericht:
    """Vermerkt den E-Mail-Versand an einem abgeschlossenen Bericht (sonst unveränderlich)."""
    with conn:
        b = get(conn, id)
        setattr(b, "gesendet_kunde" if an == "kunde" else "gesendet_eichamt", zeitpunkt)
        conn.execute("UPDATE bericht SET daten=? WHERE id=?", (_encode(b), id))
    return get(conn, id)


def next_nr(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COALESCE(MAX(nr), 0) + 1 FROM bericht").fetchone()[0]


def last_for_kennzeichen(conn: sqlite3.Connection, kz: str) -> Bericht | None:
    row = conn.execute("SELECT * FROM bericht WHERE kz_norm=? ORDER BY id DESC LIMIT 1",
                       (norm_kennzeichen(kz),)).fetchone()
    return _decode(row) if row else None


def list_berichte(conn: sqlite3.Connection, limit: int = 50) -> list[Bericht]:
    rows = conn.execute("SELECT * FROM bericht ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [_decode(r) for r in rows]


def known_devices(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    rows = conn.execute(
        "SELECT DISTINCT COALESCE(hersteller,''), COALESCE(typ,'') FROM bericht WHERE typ <> ''").fetchall()
    out = list(SEED_DEVICES)
    for h, t in rows:
        if (h, t) not in out:
            out.append((h, t))
    return out
