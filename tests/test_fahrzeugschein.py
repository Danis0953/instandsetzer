import shutil

import pytest

from app.ocr.fahrzeugschein import parse_fahrzeugschein, read_fahrzeugschein, fix_fin
from tests.fixtures.samples import FAHRZEUGSCHEIN_OCR, FAHRZEUGSCHEIN_OCR_2
from tests.fixtures.make_fixtures import fahrzeugschein_image


def test_parse_noisy_sample():
    f = parse_fahrzeugschein(FAHRZEUGSCHEIN_OCR)
    assert f.kennzeichen == "S TX 4711"
    assert f.fin == "WVWZZZ1KZ8W123456"
    assert f.verwender_name == "Taxi Muster, Inh. Max FOUMANN e.K."
    assert f.verwender_anschrift == "Hauptstraße 12a\n70372 Stuttgart"
    assert "fin" not in f.unsicher and "kennzeichen" not in f.unsicher


def test_parse_second_layout_variant():
    f = parse_fahrzeugschein(FAHRZEUGSCHEIN_OCR_2)
    assert f.kennzeichen == "FR AK 870"
    assert f.verwender_name == "Taxi - Muster, Inh. Max BEISPIEL e.K."
    assert f.verwender_anschrift == "Hans-Bunte-Str. 9\n79108 Freiburg im Breisgau"


def test_fin_with_ocr_confusion():
    assert fix_fin("SB1ZB3AEXOE194802") == "SB1ZB3AEX0E194802"
    f = parse_fahrzeugschein("E SB1ZB3AEXOEI94802 5")
    assert f.fin == "SB1ZB3AEX0E194802"


def test_fin_wrong_length_is_unsicher():
    f = parse_fahrzeugschein("xx SB1ZB3AEXOEL194802 yy")
    assert "fin" in f.unsicher


def test_parse_empty_text():
    f = parse_fahrzeugschein("")
    assert (f.kennzeichen, f.fin, f.verwender_name, f.verwender_anschrift) == ("", "", "", "")
    assert set(f.unsicher) == {"kennzeichen", "fin", "verwender_name", "verwender_anschrift"}


@pytest.mark.tesseract
@pytest.mark.skipif(shutil.which("tesseract") is None, reason="tesseract fehlt")
def test_read_rotated_synthetic_image():
    f = read_fahrzeugschein(fahrzeugschein_image(rotate=90))
    assert f.fin == "WVWZZZ1KZ8W123456"
    assert f.kennzeichen == "S TX 4711"
