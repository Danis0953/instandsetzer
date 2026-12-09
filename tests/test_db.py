from datetime import date

import pytest

from app.db import AlreadyFinalized, connect, finalize, get, known_devices, last_for_kennzeichen, list_berichte, save_draft


@pytest.fixture
def conn(tmp_path):
    return connect(tmp_path)


def test_draft_roundtrip_with_umlauts(conn, komplett):
    komplett.verwender_name = "Müller-Lüdenscheidt Straße GmbH"
    b = save_draft(conn, komplett)
    assert b.id is not None
    g = get(conn, b.id)
    assert g.verwender_name == "Müller-Lüdenscheidt Straße GmbH"
    assert g.grund == ["Tarifprogrammierung"]
    assert g.datum == date(2026, 12, 9)
    assert g.eingriff_relevant is True and g.funktionspruefung is True
    assert g.sig11_png == komplett.sig11_png
    assert g.status == "entwurf"


def test_save_draft_updates_existing(conn, komplett):
    b = save_draft(conn, komplett)
    b.konstante = "6000"
    save_draft(conn, b)
    assert get(conn, b.id).konstante == "6000"
    assert len(list_berichte(conn)) == 1


def test_finalize_assigns_sequential_nr(conn, komplett):
    a = save_draft(conn, komplett)
    komplett.id = None
    b = save_draft(conn, komplett)
    assert finalize(conn, a.id, "a.pdf").nr == 1
    fb = finalize(conn, b.id, "b.pdf")
    assert fb.nr == 2 and fb.status == "abgeschlossen" and fb.pdf_path == "b.pdf"


def test_finalize_twice_raises(conn, komplett):
    a = save_draft(conn, komplett)
    finalize(conn, a.id, "a.pdf")
    with pytest.raises(AlreadyFinalized):
        finalize(conn, a.id, "a.pdf")


def test_save_draft_on_finalized_raises(conn, komplett):
    a = save_draft(conn, komplett)
    f = finalize(conn, a.id, "a.pdf")
    f.konstante = "1"
    with pytest.raises(AlreadyFinalized):
        save_draft(conn, f)


def test_last_for_kennzeichen_normalizes(conn, komplett):
    save_draft(conn, komplett)
    komplett.id = None
    komplett.typ = "NEU"
    save_draft(conn, komplett)
    found = last_for_kennzeichen(conn, "fr-ak 870")
    assert found is not None and found.typ == "NEU"
    assert last_for_kennzeichen(conn, "S X 1") is None


def test_known_devices_includes_seed_and_saved(conn, komplett):
    komplett.hersteller, komplett.typ = "Kienzle", "Argo"
    save_draft(conn, komplett)
    devs = known_devices(conn)
    assert ("Semitron", "P6S2") in devs
    assert ("", "WSZ-07") in devs
    assert ("Kienzle", "Argo") in devs


def test_version_increments_and_stale_write_rejected(conn, komplett):
    from app.db import StaleVersion
    a = save_draft(conn, komplett)
    assert a.version == 1
    a.konstante = "1"
    b = save_draft(conn, a)
    assert b.version == 2
    a.konstante = "alt"  # a hat noch version 1
    with pytest.raises(StaleVersion):
        save_draft(conn, a, expected_version=1)
    assert get(conn, a.id).konstante == "1"
