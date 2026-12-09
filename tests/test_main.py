from app.main import write_address_file


def test_write_address_file(tmp_path):
    p = write_address_file(tmp_path, "192.168.1.20", 8080)
    assert p == tmp_path / "Daten" / "ADRESSE.txt"
    assert "http://192.168.1.20:8080" in p.read_text(encoding="utf-8")
