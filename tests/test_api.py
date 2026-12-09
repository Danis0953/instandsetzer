import base64

import pytest
from fastapi.testclient import TestClient

from app import api
from app.ocr.fahrzeugschein import FahrzeugFelder
from app.ocr.typenschild import GeraetFelder
from tests.conftest import PNG_SIG

SIG = "data:image/png;base64," + base64.b64encode(PNG_SIG).decode()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "read_fahrzeugschein", lambda b: FahrzeugFelder(
        "FR AK 870", "SB1ZB3AEX0E194802", "Taxi Muster", "Hauptstraße 1\n70372 Stuttgart", []))
    monkeypatch.setattr(api, "read_typenschild", lambda b, known: GeraetFelder(
        "Taxameter", "Semitron", "P6S2", "2649309", "2026", "T11204", ["baujahr"]))
    c = TestClient(api.create_app(tmp_path))
    c.root = tmp_path
    return c


ARBEIT = {"kuerzel": "DA", "grund": ["Tarifprogrammierung"], "eingriff_relevant": True,
          "messtech_pruefung": True, "funktionspruefung": True, "name11": "MUSTER", "sig11_png": SIG}


def _new(client):
    r = client.post("/api/berichte", json={})
    assert r.status_code == 200
    return r.json()["id"]


def test_happy_path(client):
    bid = _new(client)
    r = client.post("/api/ocr/fahrzeugschein", data={"bericht_id": bid}, files={"foto": ("fs.jpg", b"jpg", "image/jpeg")})
    assert r.json()["fin"] == "SB1ZB3AEX0E194802"
    r = client.post("/api/ocr/typenschild", data={"bericht_id": bid}, files={"foto": ("t.jpg", b"jpg", "image/jpeg")})
    assert r.json()["unsicher"] == ["baujahr"]
    felder = {**r.json(), **client.post("/api/ocr/fahrzeugschein", files={"foto": ("a.jpg", b"x", "image/jpeg")}).json()}
    felder.pop("unsicher")
    r = client.put(f"/api/berichte/{bid}", json={**felder, **ARBEIT})
    assert r.status_code == 200, r.text
    assert client.get(f"/api/berichte/{bid}/pruefung").json()["errors"] == []
    assert client.get(f"/api/berichte/{bid}/vorschau.pdf").content.startswith(b"%PDF")
    r = client.post(f"/api/berichte/{bid}/abschliessen")
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["status"] == "abgeschlossen" and b["nr"] == 1
    assert b["pdf_path"].endswith("_FR-AK-870_Nr0001.pdf")
    from pathlib import Path
    assert Path(b["pdf_path"]).exists()
    assert list((client.root / "Fotos").rglob("fahrzeugschein*.jpg"))


def test_finalized_is_immutable(client):
    bid = _new(client)
    client.put(f"/api/berichte/{bid}", json={"kennzeichen": "S X 1", "fin": "WVWZZZ1KZ8W123456",
                                             "messgeraeteart": "Taxameter", "hersteller": "H", "typ": "T",
                                             "fabrik_nr": "1", "verwender_name": "V", "verwender_anschrift": "A\nB", **ARBEIT})
    assert client.post(f"/api/berichte/{bid}/abschliessen").status_code == 200
    assert client.put(f"/api/berichte/{bid}", json={"konstante": "1"}).status_code == 409
    assert client.post(f"/api/berichte/{bid}/abschliessen").status_code == 409


def test_abschliessen_missing_fin_422(client):
    bid = _new(client)
    r = client.post(f"/api/berichte/{bid}/abschliessen")
    assert r.status_code == 422
    assert "fin" in r.json()["detail"]["errors"]


def test_ocr_failure_returns_empty_fields(client, monkeypatch):
    def boom(b):
        raise ValueError("Bild kaputt")
    monkeypatch.setattr(api, "read_fahrzeugschein", boom)
    r = client.post("/api/ocr/fahrzeugschein", files={"foto": ("a.jpg", b"x", "image/jpeg")})
    assert r.status_code == 200
    assert r.json()["fin"] == "" and "fin" in r.json()["unsicher"]


def test_settings_hide_password(client):
    r = client.put("/api/einstellungen", json={"smtp_host": "mail.gmx.net", "smtp_password": "geheim"})
    assert r.status_code == 200
    s = client.get("/api/einstellungen").json()
    assert s["smtp_host"] == "mail.gmx.net" and s["smtp_password"] == ""
    client.put("/api/einstellungen", json={"smtp_password": ""})  # leer = unverändert
    from app.config import load_settings
    assert load_settings(client.root).smtp_password == "geheim"


def test_fahrzeug_lookup_prefills(client):
    bid = _new(client)
    client.put(f"/api/berichte/{bid}", json={"kennzeichen": "FR AK 870", "fin": "X", "typ": "P6S2"})
    r = client.get("/api/fahrzeug/fr-ak870")
    assert r.status_code == 200 and r.json()["fin"] == "X" and r.json()["typ"] == "P6S2"
    assert "konstante" not in r.json()
    assert client.get("/api/fahrzeug/XX").status_code == 404


def test_send_without_mail_config_400(client):
    bid = _new(client)
    client.put(f"/api/berichte/{bid}", json={"kennzeichen": "S X 1", "fin": "F", "messgeraeteart": "Taxameter",
                                             "hersteller": "H", "typ": "T", "fabrik_nr": "1", "verwender_name": "V",
                                             "verwender_anschrift": "A\nB", **ARBEIT})
    client.post(f"/api/berichte/{bid}/abschliessen")
    r = client.post(f"/api/berichte/{bid}/senden", json={"an": "eichamt"})
    assert r.status_code == 400 and "E-Mail" in r.json()["detail"]


def test_send_on_draft_409(client):
    bid = _new(client)
    assert client.post(f"/api/berichte/{bid}/senden", json={"an": "eichamt"}).status_code == 409


def test_root_serves_frontend(client):
    assert client.get("/").status_code == 200


def test_settings_cannot_set_tesseract_cmd(client):
    client.put("/api/einstellungen", json={"tesseract_cmd": "C:/Instandsetzer/Fotos/x/fahrzeugschein.jpg"})
    from app.config import load_settings
    assert load_settings(client.root).tesseract_cmd == ""
    assert "tesseract_cmd" not in client.get("/api/einstellungen").json()


def test_changing_smtp_host_drops_stored_password(client):
    client.put("/api/einstellungen", json={"smtp_host": "mail.gmx.net", "smtp_password": "geheim"})
    client.put("/api/einstellungen", json={"smtp_host": "evil.example", "smtp_password": ""})
    from app.config import load_settings
    assert load_settings(client.root).smtp_password == ""


def test_same_smtp_host_keeps_password(client):
    client.put("/api/einstellungen", json={"smtp_host": "mail.gmx.net", "smtp_password": "geheim"})
    client.put("/api/einstellungen", json={"smtp_host": "mail.gmx.net", "eichamt_email": "a@b.de"})
    from app.config import load_settings
    assert load_settings(client.root).smtp_password == "geheim"


def test_stale_put_is_409(client):
    bid = _new(client)
    v = client.get(f"/api/berichte/{bid}").json()["version"]
    assert client.put(f"/api/berichte/{bid}", json={"konstante": "1", "version": v}).status_code == 200
    r = client.put(f"/api/berichte/{bid}", json={"konstante": "2", "version": v})
    assert r.status_code == 409 and "anderen Gerät" in r.json()["detail"]
    assert client.get(f"/api/berichte/{bid}").json()["konstante"] == "1"


def test_unsicher_persisted(client):
    bid = _new(client)
    client.put(f"/api/berichte/{bid}", json={"unsicher": ["baujahr"]})
    assert client.get(f"/api/berichte/{bid}").json()["unsicher"] == ["baujahr"]
    assert "baujahr" in client.get(f"/api/berichte/{bid}/pruefung").json()["warnings"]


def _fertig(client):
    bid = _new(client)
    client.put(f"/api/berichte/{bid}", json={"kennzeichen": "S X 1", "fin": "F", "messgeraeteart": "Taxameter",
                                             "hersteller": "H", "typ": "T", "fabrik_nr": "1", "verwender_name": "V",
                                             "verwender_anschrift": "A\nB", "kunde_email": "k@b.de", **ARBEIT})
    client.post(f"/api/berichte/{bid}/abschliessen")
    return bid


def test_send_success_is_recorded(client, monkeypatch):
    monkeypatch.setattr(api.mailer, "send_report", lambda *a, **k: None)
    bid = _fertig(client)
    assert client.get(f"/api/berichte/{bid}").json()["gesendet_eichamt"] == ""
    assert client.post(f"/api/berichte/{bid}/senden", json={"an": "eichamt"}).status_code == 200
    b = client.get(f"/api/berichte/{bid}").json()
    assert b["gesendet_eichamt"] != "" and b["gesendet_kunde"] == ""
    assert client.get("/api/berichte").json()[0]["gesendet_eichamt"] != ""


def test_failed_send_not_recorded(client):
    bid = _fertig(client)
    client.post(f"/api/berichte/{bid}/senden", json={"an": "eichamt"})
    assert client.get(f"/api/berichte/{bid}").json()["gesendet_eichamt"] == ""
