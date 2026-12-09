from datetime import date
from pathlib import Path

from app.config import ensure_layout, load_settings, save_settings, report_pdf_path, photo_dir


def test_ensure_layout_creates_dirs(tmp_path):
    ensure_layout(tmp_path)
    for d in ("Berichte", "Fotos", "Daten"):
        assert (tmp_path / d).is_dir()


def test_defaults_contain_header(tmp_path):
    s = load_settings(tmp_path)
    assert s.kennung == "BW"
    assert s.nummer == "489"
    assert s.kbs == "BW 489"
    assert s.absender[0] == "Taxi Auto Zentrale Stuttgart"
    assert s.behoerde[0] == "Eichamt Fellbach"


def test_settings_roundtrip(tmp_path):
    ensure_layout(tmp_path)
    s = load_settings(tmp_path)
    s.smtp_host = "mail.gmx.net"
    s.mitarbeiter = [{"kuerzel": "DA", "name": "Danis"}]
    save_settings(tmp_path, s)
    s2 = load_settings(tmp_path)
    assert s2.smtp_host == "mail.gmx.net"
    assert s2.mitarbeiter == [{"kuerzel": "DA", "name": "Danis"}]


def test_report_pdf_path(tmp_path):
    p = report_pdf_path(tmp_path, date(2026, 12, 9), "FR AK870", 1)
    assert p == tmp_path / "Berichte" / "2026" / "12" / "2026-12-09_FR-AK870_Nr0001.pdf"


def test_report_pdf_path_strips_unsafe_chars(tmp_path):
    p = report_pdf_path(tmp_path, date(2026, 1, 2), "S-TX 12/3", 12)
    assert p.name == "2026-01-02_S-TX-123_Nr0012.pdf"


def test_photo_dir(tmp_path):
    assert photo_dir(tmp_path, date(2026, 12, 9), 7) == tmp_path / "Fotos" / "2026" / "12" / "7"
