import shutil

import pytest

from app.ocr.typenschild import parse_typenschild, read_typenschild
from tests.fixtures.make_fixtures import typenschild_image

KNOWN = [("Semitron", "P6S2"), ("", "WSZ-07")]


def test_wsz07_plate():
    t = "WSZ-07\n034872/26\nk 2.000-50.000 p/km\nE3, M3,\nDE-24-M-PTB-0040"
    g = parse_typenschild(t, [], KNOWN)
    assert g.typ == "WSZ-07"
    assert g.fabrik_nr == "034872/26"
    assert g.baujahr == "2026"
    assert g.zulassung == "DE-24-M-PTB-0040"
    assert g.messgeraeteart == "Wegstreckenzähler"


def test_semitron_plate():
    t = "ui Yn — NEE born SEMITRON an 2649309 P6S2 > & Worin\nM26 0122 Approval Nr. 711204 , 103"
    g = parse_typenschild(t, [], KNOWN)
    assert g.hersteller == "Semitron"
    assert g.typ == "P6S2"
    assert g.fabrik_nr == "2649309"
    assert g.baujahr == "2026"
    assert g.zulassung == "T11204"
    assert g.messgeraeteart == "Taxameter"


def test_sn_label():
    g = parse_typenschild("SEMITRON SN: 2649309 P6S2", [], KNOWN)
    assert g.fabrik_nr == "2649309"


def test_notified_body_number_is_not_baujahr():
    g = parse_typenschild("0122", [], KNOWN)
    assert g.baujahr == ""


def test_parse_empty_text():
    g = parse_typenschild("", [], KNOWN)
    assert (g.hersteller, g.typ, g.fabrik_nr, g.baujahr, g.zulassung) == ("", "", "", "", "")
    assert {"hersteller", "typ", "fabrik_nr", "baujahr", "zulassung"} <= set(g.unsicher)


def test_datamatrix_wins_over_ocr():
    g = parse_typenschild("WSZ-07\n034872/26", ["034873"], KNOWN)
    assert g.fabrik_nr.startswith("034873")


def test_unknown_device_kept_empty_and_unsicher():
    g = parse_typenschild("irgendwas", [], KNOWN)
    assert g.typ == "" and "typ" in g.unsicher


@pytest.mark.tesseract
@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract fehlt")
def test_read_synthetic_plate():
    g = read_typenschild(typenschild_image(), KNOWN)
    assert g.hersteller == "Semitron"
    assert g.fabrik_nr == "2649309"
    assert g.zulassung == "T11204"


def test_merge_passes_votes_and_flags_disagreement():
    from app.ocr.typenschild import merge_passes
    texts = ["SEMITRON SN: 2649309 P6S2 M26 Approval Nr. T11204",
             "SEMITRON Sn: 2649309 P6S2 M25 Approval Nr. T11204",
             "SEMITRON an 264939 P6S2 M26"]
    g = merge_passes([parse_typenschild(t, [], KNOWN) for t in texts])
    assert g.fabrik_nr == "2649309"
    assert g.baujahr == "2026" and "baujahr" in g.unsicher
    assert g.zulassung == "T11204"
    assert g.hersteller == "Semitron" and "hersteller" not in g.unsicher


def test_ocr_pass_timeout_is_skipped(monkeypatch):
    from app.ocr import engine
    from tests.fixtures.make_fixtures import typenschild_image
    calls = {"n": 0}

    def fake(img, lang=None, config=None, timeout=0):
        assert timeout > 0
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("Tesseract process timeout")
        return "SEMITRON SN: 2649309"
    monkeypatch.setattr(engine.pytesseract, "image_to_string", fake)
    monkeypatch.setattr(engine, "best_rotation", lambda img, sparse=False: img)
    texts = engine.ocr_passes(typenschild_image())
    assert len(texts) == 4 and all("2649309" in t for t in texts)
