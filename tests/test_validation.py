from app.validation import validate


def test_complete_has_no_errors(komplett):
    errors, _ = validate(komplett)
    assert errors == []


def test_missing_fin_is_error(komplett):
    komplett.fin = " "
    assert "fin" in validate(komplett)[0]


def test_all_core_fields_required(komplett):
    for f in ("messgeraeteart", "hersteller", "typ", "fabrik_nr", "kennzeichen",
              "verwender_name", "verwender_anschrift", "kuerzel", "name11"):
        setattr(komplett, f, "")
    errors = validate(komplett)[0]
    for f in ("messgeraeteart", "hersteller", "typ", "fabrik_nr", "kennzeichen",
              "verwender_name", "verwender_anschrift", "kuerzel", "name11"):
        assert f in errors


def test_empty_grund_is_error(komplett):
    komplett.grund = []
    assert "grund" in validate(komplett)[0]


def test_unanswered_pruefung_is_error(komplett):
    komplett.messtech_pruefung = None
    komplett.eingriff_relevant = None
    errors = validate(komplett)[0]
    assert "messtech_pruefung" in errors and "eingriff_relevant" in errors


def test_missing_signature_11_is_error(komplett):
    komplett.sig11_png = None
    assert "sig11_png" in validate(komplett)[0]


def test_late_calibration_requires_sig7(komplett):
    komplett.verspaetete_eichung = True
    errors = validate(komplett)[0]
    assert "sig7_png" in errors and "name7" in errors


def test_no_late_calibration_no_sig7_needed(komplett):
    komplett.verspaetete_eichung = False
    assert "sig7_png" not in validate(komplett)[0]


def test_sonstiges_without_text_is_warning_only(komplett):
    komplett.grund = ["Sonstige Wartungsarbeiten"]
    errors, warnings = validate(komplett)
    assert errors == [] and "grund_sonstiges" in warnings


def test_empty_konstante_is_warning_only(komplett):
    komplett.konstante = ""
    errors, warnings = validate(komplett)
    assert errors == [] and "konstante" in warnings


def test_unsicher_fields_are_warnings(komplett):
    komplett.unsicher = ["baujahr", "fabrik_nr"]
    errors, warnings = validate(komplett)
    assert errors == [] and "fabrik_nr" in warnings and "baujahr" in warnings


def test_fin_wrong_format_is_warning(komplett):
    komplett.fin = "SB1ZB3AEX0E19480"  # 16 Zeichen
    assert "fin_format" in validate(komplett)[1]
    komplett.fin = "SB1ZB3AEXOE194802"  # O ist in einer FIN nicht erlaubt
    assert "fin_format" in validate(komplett)[1]


def test_valid_fin_no_format_warning(komplett):
    assert "fin_format" not in validate(komplett)[1]
