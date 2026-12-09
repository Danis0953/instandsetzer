"""HTTP-Schnittstelle für Handy und Tablet."""
from __future__ import annotations

import base64
import threading
from dataclasses import asdict, fields
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import db, mailer, printer
from .config import ensure_layout, load_settings, photo_dir, report_pdf_path, save_settings
from .models import Bericht, Settings
from .ocr.engine import configure as configure_ocr
from .ocr.fahrzeugschein import FahrzeugFelder, read_fahrzeugschein
from .ocr.typenschild import GeraetFelder, read_typenschild
from .pdf import render_pdf
from .validation import LABELS, validate

WEB_DIR = Path(__file__).resolve().parents[1] / "web"
VEHICLE_FIELDS = ["kennzeichen", "fin", "verwender_name", "verwender_anschrift", "messgeraeteart",
                  "hersteller", "typ", "fabrik_nr", "baujahr", "zulassung"]
_BERICHT_FIELDS = {f.name for f in fields(Bericht)} - {"id", "nr", "status", "pdf_path", "version",
                                                      "gesendet_eichamt", "gesendet_kunde"}
# tesseract_cmd nur direkt am PC (einstellungen.json / TESSERACT_CMD), nie übers Netz: sonst könnte ein
# hochgeladenes "Foto" als Programm gestartet werden.
_SETTINGS_FIELDS = {f.name for f in fields(Settings)} - {"tesseract_cmd"}


def _sig_to_bytes(v):
    if not v:
        return None
    if isinstance(v, str) and v.startswith("data:"):
        v = v.split(",", 1)[1]
    return base64.b64decode(v)


def to_json(b: Bericht) -> dict:
    d = asdict(b)
    d["datum"] = b.datum.isoformat()
    for k in ("sig7_png", "sig11_png"):
        d[k] = ("data:image/png;base64," + base64.b64encode(d[k]).decode()) if d[k] else None
    return d


def apply_changes(b: Bericht, changes: dict) -> Bericht:
    for k, v in changes.items():
        if k not in _BERICHT_FIELDS:
            continue
        if k == "datum":
            v = date.fromisoformat(v) if v else date.today()
        elif k in ("sig7_png", "sig11_png"):
            v = _sig_to_bytes(v)
        elif k in ("grund", "unsicher"):
            v = [str(x) for x in (v or [])]
        elif k in ("verspaetete_eichung", "kennzeichen_angebracht", "sicherungszeichen_ersetzt"):
            v = bool(v)
        elif k in ("eingriff_relevant", "messtech_pruefung", "funktionspruefung"):
            v = None if v is None else bool(v)
        else:
            v = "" if v is None else str(v)
        setattr(b, k, v)
    return b


class SendenBody(BaseModel):
    an: str = "eichamt"


def create_app(root: Path) -> FastAPI:
    ensure_layout(root)
    conn = db.connect(root)
    lock = threading.Lock()
    configure_ocr(load_settings(root).tesseract_cmd)
    app = FastAPI(title="Instandsetzer")

    def _get(bid: int) -> Bericht:
        try:
            return db.get(conn, bid)
        except db.NotFound:
            raise HTTPException(404, "Bericht nicht gefunden")

    def _final(bid: int) -> Bericht:
        b = _get(bid)
        if b.status != "abgeschlossen":
            raise HTTPException(409, "Bericht ist noch nicht abgeschlossen")
        return b

    def _save_photo(bericht_id, name: str, data: bytes) -> None:
        if not bericht_id:
            return
        b = _get(int(bericht_id))
        d = photo_dir(root, b.datum, b.id)
        d.mkdir(parents=True, exist_ok=True)
        n = len(list(d.glob(f"{name}*.jpg")))
        (d / f"{name}{'' if n == 0 else f'_{n + 1}'}.jpg").write_bytes(data)

    # Einstellungen
    @app.get("/api/einstellungen")
    def get_settings():
        d = asdict(load_settings(root))
        d["smtp_password"] = ""
        d.pop("tesseract_cmd", None)
        return d

    @app.put("/api/einstellungen")
    def put_settings(changes: dict):
        s = load_settings(root)
        new_host = changes.get("smtp_host")
        if new_host is not None and new_host != s.smtp_host and not changes.get("smtp_password"):
            # Neuer Server ohne neues Passwort: gespeichertes Passwort nicht an fremden Server schicken
            s.smtp_password = ""
        for k, v in changes.items():
            if k not in _SETTINGS_FIELDS or (k == "smtp_password" and not v):
                continue
            if k == "smtp_port":
                v = int(v or 587)
            setattr(s, k, v)
        save_settings(root, s)
        configure_ocr(s.tesseract_cmd)
        return get_settings()

    @app.post("/api/einstellungen/mailtest")
    def mailtest():
        try:
            mailer.test_connection(load_settings(root))
        except (mailer.MailConfigError, mailer.MailSendError) as e:
            raise HTTPException(400, str(e))
        return {"ok": True}

    @app.get("/api/mitarbeiter")
    def mitarbeiter():
        return load_settings(root).mitarbeiter

    @app.get("/api/geraete")
    def geraete():
        with lock:
            return [{"hersteller": h, "typ": t} for h, t in db.known_devices(conn)]

    @app.get("/api/fahrzeug/{kennzeichen}")
    def fahrzeug(kennzeichen: str):
        with lock:
            b = db.last_for_kennzeichen(conn, kennzeichen)
        if b is None:
            raise HTTPException(404, "Fahrzeug noch nicht bekannt")
        return {k: getattr(b, k) for k in VEHICLE_FIELDS}

    # Texterkennung
    @app.post("/api/ocr/fahrzeugschein")
    def ocr_fahrzeugschein(foto: UploadFile = File(...), bericht_id: int | None = Form(None)):
        data = foto.file.read()
        _save_photo(bericht_id, "fahrzeugschein", data)
        try:
            f = read_fahrzeugschein(data)
        except Exception:
            f = FahrzeugFelder(unsicher=["kennzeichen", "fin", "verwender_name", "verwender_anschrift"])
        return asdict(f)

    @app.post("/api/ocr/typenschild")
    def ocr_typenschild(foto: UploadFile = File(...), bericht_id: int | None = Form(None)):
        data = foto.file.read()
        _save_photo(bericht_id, "typenschild", data)
        with lock:
            known = db.known_devices(conn)
        try:
            g = read_typenschild(data, known)
        except Exception:
            g = GeraetFelder(unsicher=["messgeraeteart", "hersteller", "typ", "fabrik_nr", "baujahr", "zulassung"])
        return asdict(g)

    # Berichte
    @app.post("/api/berichte")
    def neu(changes: dict | None = None):
        with lock:
            return to_json(db.save_draft(conn, apply_changes(Bericht(), changes or {})))

    @app.get("/api/berichte")
    def liste():
        with lock:
            return [{"id": b.id, "nr": b.nr, "status": b.status, "kennzeichen": b.kennzeichen,
                     "datum": b.datum.isoformat(), "kuerzel": b.kuerzel, "gesendet_eichamt": b.gesendet_eichamt}
                    for b in db.list_berichte(conn)]

    @app.get("/api/berichte/{bid}")
    def lesen(bid: int):
        with lock:
            return to_json(_get(bid))

    @app.put("/api/berichte/{bid}")
    def aendern(bid: int, changes: dict):
        with lock:
            b = _get(bid)
            if b.status != "entwurf":
                raise HTTPException(409, "Bericht ist abgeschlossen und kann nicht mehr geändert werden")
            expected = changes.get("version")
            try:
                return to_json(db.save_draft(conn, apply_changes(b, changes),
                                             expected_version=int(expected) if expected is not None else None))
            except db.AlreadyFinalized:
                raise HTTPException(409, "Bericht ist abgeschlossen und kann nicht mehr geändert werden")
            except db.StaleVersion:
                raise HTTPException(409, "Der Bericht wurde inzwischen auf einem anderen Gerät geändert. "
                                         "Er wird neu geladen, bitte Eingaben prüfen.")

    @app.get("/api/berichte/{bid}/pruefung")
    def pruefung(bid: int):
        with lock:
            errors, warnings = validate(_get(bid))
        return {"errors": errors, "warnings": warnings, "labels": LABELS}

    @app.get("/api/berichte/{bid}/vorschau.pdf")
    def vorschau(bid: int):
        with lock:
            b = _get(bid)
        if b.status == "abgeschlossen" and b.pdf_path and Path(b.pdf_path).exists():
            return FileResponse(b.pdf_path, media_type="application/pdf")
        return Response(render_pdf(b, load_settings(root)), media_type="application/pdf")

    @app.post("/api/berichte/{bid}/abschliessen")
    def abschliessen(bid: int):
        with lock:
            b = _get(bid)
            if b.status != "entwurf":
                raise HTTPException(409, "Bericht ist bereits abgeschlossen")
            errors, warnings = validate(b)
            if errors:
                raise HTTPException(422, {"errors": errors, "labels": {e: LABELS.get(e, e) for e in errors}})
            path = report_pdf_path(root, b.datum, b.kennzeichen, db.next_nr(conn))
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise HTTPException(409, f"Datei existiert bereits: {path.name}")
            path.write_bytes(render_pdf(b, load_settings(root)))
            return to_json(db.finalize(conn, bid, str(path)))

    @app.post("/api/berichte/{bid}/drucken")
    def drucken(bid: int):
        b = _final(bid)
        try:
            printer.print_pdf(Path(b.pdf_path), copies=2)
        except printer.PrintError as e:
            raise HTTPException(400, str(e))
        return {"ok": True}

    @app.post("/api/berichte/{bid}/senden")
    def senden(bid: int, body: SendenBody):
        b = _final(bid)
        s = load_settings(root)
        to = s.eichamt_email if body.an == "eichamt" else b.kunde_email
        betreff = f"Instandsetzungsbenachrichtigung {b.kennzeichen} {b.datum.strftime('%d.%m.%Y')} ({s.kbs})"
        try:
            mailer.send_report(s, to, Path(b.pdf_path), betreff)
        except (mailer.MailConfigError, mailer.MailSendError) as e:
            raise HTTPException(400, str(e))
        with lock:
            db.mark_sent(conn, bid, body.an, datetime.now().isoformat(timespec="minutes"))
        return {"ok": True, "an": to}

    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app
