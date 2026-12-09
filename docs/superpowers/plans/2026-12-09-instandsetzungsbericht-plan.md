# Instandsetzungsbericht digital – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A local web app on the Windows workshop PC. Workshop phone and tablet open it in the browser to fill in the "Instandsetzungsbenachrichtigung (gem. § 55 MessEV)" from photos (offline OCR), add the work manually, capture the customer's signature, and print it or email it as a PDF.

**Architecture:** A Python FastAPI server runs on the PC (autostart) and serves a static single-page frontend (vanilla HTML/JS, yellow-black). OCR runs on the server with Tesseract plus OpenCV preprocessing and a DataMatrix decoder. Data lives in SQLite and files under one root folder. The PDF is drawn with ReportLab in the form's layout. Email goes out via generic SMTP, and printing goes to the Windows default printer.

**Tech Stack:** Python 3.12, FastAPI + Uvicorn, SQLite (stdlib `sqlite3`), pytesseract + Tesseract 5 (`deu`), opencv-python-headless, pylibdmtx, ReportLab, smtplib (stdlib), SumatraPDF portable (printing), PyInstaller, pytest + httpx.

**Spec:** `konzept/2026-12-09-instandsetzungsbericht-design.md` (form template: `konzept/Instandsetzungsbenachrichtigung_V1.pdf`)

## Global Constraints

- No cloud or external service for OCR or storage. Only SMTP email leaves the PC.
- Everything lives under one root folder, default `C:\Instandsetzer` (configurable via env `INSTANDSETZER_ROOT`): `Berichte\YYYY\MM\`, `Fotos\YYYY\MM\<id>\`, `Daten\instandsetzer.db`.
- PDF file name: `YYYY-MM-DD_<Kennzeichen ohne Leerzeichen, mit Bindestrichen>_Nr<4-stellig>.pdf`, e.g. `2026-12-09_FR-AK870_Nr0001.pdf`.
- Fixed header values (settings, defaults): Absender "Taxi Auto Zentrale Stuttgart, Karlsbader Str. 42, 70372 Stuttgart"; Behörde "Eichamt Fellbach, Stuttgarter Str. 86, 70376 Stuttgart"; Kennung "BW", Nummer "489"; KBS number for item 10 "BW 489".
- Required to finalize: Messgeräteart, Hersteller, Typ, Fabrik-Nr., Kfz-Kennzeichen, **FIN (always)**, Verwender name + address, Datum, Kürzel, ≥1 reason in item 5, item 8 answered, both item 9 questions answered, signature + printed name for item 11, and for item 7 only if `verspaetete_eichung` is set. Everything else is optional and only produces a warning.
- A finalized report is immutable (API returns 409 on change).
- UI: yellow `#FFD100` / black `#111111`, minimum tap target 48 px, German labels. Items 5–10 are manual (tap/keyboard) with no templates. Numeric fields use `inputmode="numeric"`.
- Camera via `<input type="file" accept="image/*" capture="environment">`, which works over plain HTTP in the LAN, so no HTTPS is needed.
- The generated PDF is black and white and follows the template's sections 1–11 and its header.

## Review Focus

1. Photo sideways or upside down (Fahrzeugschein is usually photographed rotated 90°). OCR still finds fields: auto-rotate by trying 0/90/180/270 and keeping the result with the best keyword score (Task 4 test with rotated fixture).
2. OCR returns garbage or nothing (glare on the Typenschild). The app must not crash, the fields stay empty and get flagged, and typing is still possible (Task 5 test `test_parse_empty_text`, Task 8 test `test_ocr_failure_returns_empty_fields`).
3. Two devices edit the same report, or the report is changed after finalizing. Return 409 and never overwrite a finalized PDF (Task 8 `test_finalized_is_immutable`).
4. SMTP not configured or wrong password. Show a clear German error, keep the report finalized, and allow resending (Task 7 `test_send_without_config_raises_config_error`).
5. Umlauts/ß and long names in Verwender/address. The PDF renders them and wraps long text instead of overflowing (Task 6 `test_pdf_umlauts_and_long_address`).

---

## File Structure

```
instandsetzer/
  app/
    config.py          # paths, settings load/save (JSON in Daten\einstellungen.json)
    db.py              # sqlite schema + repository functions
    models.py          # dataclasses Bericht, Fahrzeug, Geraet, Mitarbeiter, Settings
    validation.py      # required fields
    ocr/engine.py      # image preprocessing, rotation, tesseract, datamatrix
    ocr/fahrzeugschein.py  # text -> vehicle fields
    ocr/typenschild.py     # text/datamatrix -> device fields
    pdf.py             # report -> PDF bytes
    mailer.py          # SMTP send
    printer.py         # print via SumatraPDF
    api.py             # FastAPI routes
    main.py            # uvicorn entry
  web/ index.html, app.js, signature.js, style.css
  tests/ ... + tests/fixtures/ (synthetic images; NO real customer photos in repo)
  packaging/ build.ps1, install-autostart.ps1, README-Installation.md
```

### Task 1: Settings and folder layout

**Files:** Create `app/config.py`, `app/models.py`, `tests/test_config.py`, `pyproject.toml`

**Interfaces:**
- Produces: `Settings` dataclass (absender: list[str], behoerde: list[str], kennung="BW", nummer="489", kbs="BW 489", eichamt_email="", smtp_host="", smtp_port=587, smtp_user="", smtp_password="", smtp_starttls=True, absender_email="", mitarbeiter: list[dict{kuerzel, name}]); `root() -> Path`; `ensure_layout(root: Path) -> None`; `load_settings(root) -> Settings`; `save_settings(root, s) -> None`; `report_pdf_path(root, datum: date, kennzeichen: str, nr: int) -> Path`; `photo_dir(root, datum, bericht_id) -> Path`.

- [ ] Step 1: Tests: `test_ensure_layout_creates_dirs` (Berichte, Fotos, Daten exist); `test_defaults_contain_header` (kennung=="BW", nummer=="489", kbs=="BW 489", absender[0]=="Taxi Auto Zentrale Stuttgart"); `test_settings_roundtrip`; `test_report_pdf_path` → `root/"Berichte/2026/12/2026-12-09_FR-AK870_Nr0001.pdf"` for kennzeichen `"FR AK870"`.
- [ ] Step 2: Run `pytest tests/test_config.py -v` → FAIL.
- [ ] Step 3: Implement. Settings live as JSON in `Daten/einstellungen.json`, and defaults apply when the file is missing.
- [ ] Step 4: Run → PASS. Step 5: Commit `feat: settings and folder layout`.

### Task 2: Database and repository

**Files:** Create `app/db.py`, `tests/test_db.py`; Modify `app/models.py`

**Interfaces:**
- Produces: dataclass `Bericht` with fields: id:int|None, nr:int|None, status:"entwurf"|"abgeschlossen", kennzeichen, fin, verwender_name, verwender_anschrift (multi-line str), messgeraeteart ("Taxameter"|"Wegstreckenzähler"), hersteller, typ, fabrik_nr, baujahr, zulassung, datum:date, kuerzel, grund: list[str] (subset of `GRUENDE = ["Taxametertausch","Tarifprogrammierung","Gerätekonstante eingestellt","Impulsgeber getauscht","Zeit/Datum korrigiert","Sonstige Wartungsarbeiten"]`), grund_sonstiges, konstante, programm, a_eps, f_eps, verspaetete_eichung:bool, eingriff_relevant:bool|None, messtech_pruefung:bool|None, funktionspruefung:bool|None, kennzeichen_angebracht:bool, aufbringungsort, jahr_eichkennzeichen, jahr_kennzeichnung, sicherungszeichen_ersetzt:bool, sicherungszeichen_ort, eichtermin, sig7_png:bytes|None, name7, sig11_png:bytes|None, name11, kunde_email, pdf_path.
- Produces: `connect(root) -> sqlite3.Connection` (creates schema); `save_draft(conn, b) -> Bericht` (assigns id); `get(conn, id) -> Bericht`; `finalize(conn, id, pdf_path) -> Bericht` (assigns next `nr`, sets status; raises `AlreadyFinalized`); `last_for_kennzeichen(conn, kz) -> Bericht|None` (normalizes spaces/dashes/case); `list_berichte(conn, limit=50) -> list[Bericht]`; `known_devices(conn) -> list[tuple[str,str]]` (distinct hersteller, typ, seeded with ("Semitron","P6S2"), and typ "WSZ-07" with empty hersteller).

- [ ] Step 1: Tests: `test_draft_roundtrip_with_umlauts`; `test_finalize_assigns_sequential_nr` (1, then 2); `test_finalize_twice_raises`; `test_save_draft_on_finalized_raises`; `test_last_for_kennzeichen_normalizes` ("fr-ak 870" finds "FR AK870"); `test_known_devices_includes_seed_and_saved`.
- [ ] Step 2: Run → FAIL. Step 3: Implement (store `grund` as JSON, signatures as BLOB). Step 4: Run → PASS. Step 5: Commit.

### Task 3: Validation

**Files:** Create `app/validation.py`, `tests/test_validation.py`

**Interfaces:** Produces `validate(b: Bericht) -> tuple[list[str], list[str]]` (errors, warnings), with entries being field names from `Bericht`; `grund` and `sig11_png` are used as names for their errors.

- [ ] Step 1: Tests: complete fixture → `([], …)`; missing `fin` → `"fin"` in errors; empty `grund` → `"grund"`; `messtech_pruefung=None` → error; `verspaetete_eichung=True` without `sig7_png` → `"sig7_png"`; `verspaetete_eichung=False` without sig7 → no error; "Sonstige Wartungsarbeiten" chosen with empty `grund_sonstiges` → warning only; empty `konstante` → warning only.
- [ ] Step 2–5: fail → implement per Global Constraints → pass → commit.

### Task 4: OCR engine and Fahrzeugschein

**Files:** Create `app/ocr/engine.py`, `app/ocr/fahrzeugschein.py`, `tests/test_fahrzeugschein.py`, `tests/fixtures/make_fixtures.py`

**Interfaces:**
- Produces: `ocr_text(img_bytes: bytes) -> str` (decode, grayscale, CLAHE, upscale to ≥2000 px long side, try 4 rotations, return the text with the highest `_keyword_score`); `decode_datamatrix(img_bytes) -> list[str]`; `@dataclass FahrzeugFelder(kennzeichen, fin, verwender_name, verwender_anschrift, unsicher: list[str])`; `parse_fahrzeugschein(text: str) -> FahrzeugFelder`; `read_fahrzeugschein(img_bytes) -> FahrzeugFelder`.
- Parsing rules: FIN = 17 chars `[A-HJ-NPR-Z0-9]{17}` (map O→0, I→1 in candidates), Kennzeichen = `^[A-ZÄÖÜ]{1,3}[ -]?[A-Z]{1,2}[ -]?\d{1,4}[EH]?$` near "Kennzeichen"/field "A", name = lines after "C.1.1"/"Name oder Firmenname" (+ "C.1.2" Vorname), address = lines after "C.1.3"/"Anschrift" up to the PLZ line `\d{5} .+`. Any field not matched goes into `unsicher`.

- [ ] Step 1: Tests on text (no Tesseract needed) using a transcript modelled on the sample: `parse_fahrzeugschein(SAMPLE)` → kennzeichen `"FR AK870"`, fin `"SB1ZB3AEX0E194802"`, verwender_name `"Taxi - Kern, Inh. Samih FOUANI e.K."`, anschrift `"Hans-Bunte-Str. 9\n79108 Freiburg im Breisgau"`; `test_fin_with_ocr_confusion` ("SB1ZB3AEXOE194802" → corrected); `test_parse_empty_text` → all empty, all in `unsicher`.
- [ ] Step 2: Integration test (marked `@pytest.mark.tesseract`, skipped if `tesseract` missing): render the synthetic Fahrzeugschein from `make_fixtures.py` (PIL text on a light green background, rotated 90°) → `read_fahrzeugschein` finds FIN and Kennzeichen.
- [ ] Step 3–5: run fail → implement → pass → commit.

### Task 5: Typenschild

**Files:** Create `app/ocr/typenschild.py`, `tests/test_typenschild.py`

**Interfaces:**
- Consumes: `ocr_text`, `decode_datamatrix`, `known_devices` (list passed in).
- Produces: `@dataclass GeraetFelder(messgeraeteart, hersteller, typ, fabrik_nr, baujahr, zulassung, unsicher)`; `parse_typenschild(text: str, datamatrix: list[str], known: list[tuple[str,str]]) -> GeraetFelder`; `read_typenschild(img_bytes, known) -> GeraetFelder`.
- Rules: zulassung `DE-\d{2}-M?I?\d?-?PTB-\d{3,4}` (e.g. `DE-24-M-PTB-0040`) or `(Approval Nr\.?|Zulassung)\s*([A-Z]\d{3,6})`; baujahr from metrology mark `\bM(\d{2})\b` → `20xx`, else from `nnnnnn/jj`; fabrik_nr after `SN:?` or `\d{5,8}/\d{2}`; hersteller/typ = best match against `known` (case-insensitive substring); `messgeraeteart` = "Wegstreckenzähler" if "WSZ" in text, otherwise "Taxameter"; DataMatrix content is parsed with the same regexes first and wins over OCR.

- [ ] Step 1: Tests: text `"WSZ-07\n034872/26\nk 2.000-50.000 p/km\nDE-24-M-PTB-0040"` → typ "WSZ-07", fabrik_nr "034872/26", baujahr "2026", zulassung "DE-24-M-PTB-0040", art "Wegstreckenzähler"; text `"SEMITRON SN: 2649309 P6S2\nM26 0122 Approval Nr. T11204"` → hersteller "Semitron", fabrik_nr "2649309", baujahr "2026", zulassung "T11204", typ "P6S2"; `"0122"` alone must not become baujahr; `test_parse_empty_text`; datamatrix value overrides a conflicting OCR fabrik_nr.
- [ ] Step 2–5: fail → implement → pass → commit.

### Task 6: PDF generation

**Files:** Create `app/pdf.py`, `tests/test_pdf.py`; bundle DejaVuSans.ttf in `app/fonts/`

**Interfaces:** Consumes `Bericht`, `Settings`. Produces `render_pdf(b: Bericht, s: Settings) -> bytes`.

- Layout: page size 484×763 pt like the template, header block (Absender/Behörde left, triangle with Kennung/Nummer/Datum-Kürzel right), title, sections 1–11 in the template's order and wording (copy the wording verbatim from the template image), checkboxes drawn as boxes with "X", signatures placed as images in items 7/11, `DE-M` box with KBS. Wrap text with `simpleSplit`.

- [ ] Step 1: Tests (using `pypdf` text extraction): contains "Instandsetzungsbenachrichtigung (gem. § 55 MessEV)", "BW", "489", the FIN, "Taxametertausch" and a marker for the chosen box; `test_pdf_umlauts_and_long_address` (name 120 chars with "Müller-Lüdenscheidt Straße" → renders without exception, text present, one page); `test_signature_embedded` (page has ≥1 image when sig11 is set).
- [ ] Step 2: Write `scripts/preview_pdf.py` to render a sample to `out/sample.pdf`. Compare it visually against the template, a manual check by the human.
- [ ] Step 3–5: fail → implement → pass → commit.

### Task 7: Email and printing

**Files:** Create `app/mailer.py`, `app/printer.py`, `tests/test_mailer.py`

**Interfaces:** Produces `send_report(s: Settings, to: str, pdf_path: Path, betreff: str) -> None` (raises `MailConfigError` with German message when host/user missing; `MailSendError` wrapping smtplib errors); `test_connection(s) -> None`; `print_pdf(pdf_path: Path, copies: int = 2) -> None` (runs `SumatraPDF.exe -print-to-default -print-settings "{copies}x" -silent <pdf>` from the app directory; raises `PrintError`).

- Subject: `Instandsetzungsbenachrichtigung <Kennzeichen> <Datum> (BW 489)`, short German body, PDF attached.

- [ ] Step 1: Tests with `smtplib.SMTP` monkeypatched: message has attachment with correct filename, subject and recipient; `test_send_without_config_raises_config_error`; auth error → `MailSendError`; `print_pdf` builds the expected command (subprocess monkeypatched).
- [ ] Step 2–5: fail → implement → pass → commit.

### Task 8: API

**Files:** Create `app/api.py`, `app/main.py`, `tests/test_api.py`

**Interfaces (all JSON, German error messages in `detail`):**
- `GET /api/mitarbeiter`; `GET/PUT /api/einstellungen` (password never returned, empty = unchanged); `POST /api/einstellungen/mailtest`
- `GET /api/fahrzeug/{kennzeichen}` → last report's vehicle + device data or 404
- `POST /api/ocr/fahrzeugschein` and `POST /api/ocr/typenschild` (multipart `foto`, optional `bericht_id`) → parsed fields + `unsicher`; saves photo in `photo_dir`. OCR exceptions → 200 with empty fields, all marked unsicher.
- `POST /api/berichte` (create draft), `PUT /api/berichte/{id}`, `GET /api/berichte/{id}`, `GET /api/berichte`, `GET /api/berichte/{id}/vorschau.pdf`, `GET /api/berichte/{id}/pruefung` → `{errors, warnings}`
- `POST /api/berichte/{id}/abschliessen` → 422 with errors if invalid; else writes PDF to `report_pdf_path`, finalizes; 409 if already final
- `POST /api/berichte/{id}/drucken`, `POST /api/berichte/{id}/senden` (`{"an": "eichamt"|"kunde"}`) → 400 with German message on mail errors
- Serves `web/` at `/`. `main.py` binds `0.0.0.0:8080`.

- [ ] Step 1: Tests with `httpx`/TestClient and tmp root: full happy path (create → OCR with monkeypatched reader → put work fields + signature → abschliessen → PDF file exists at expected path); `test_finalized_is_immutable` (PUT → 409, second abschliessen → 409); `test_abschliessen_missing_fin_422`; `test_ocr_failure_returns_empty_fields`; `test_settings_hide_password`; `test_fahrzeug_lookup_prefills`.
- [ ] Step 2–5: fail → implement → pass → commit.

### Task 9: Frontend (yellow-black, mobile)

**Files:** Create `web/index.html`, `web/style.css`, `web/app.js`, `web/signature.js`

**Interfaces:** Consumes the Task 8 API only.

Screens (one page, step navigation, big buttons):
1. **Kürzel wählen** (stored in localStorage).
2. **Start:** "Neuer Bericht" button, a Kennzeichen field with lookup, and a list of recent reports.
3. **Fahrzeug:** a photo button "Fahrzeugschein fotografieren", the fields Kennzeichen/FIN/Verwender, a thumbnail beside the fields; `unsicher` fields get a yellow outline with a ⚠ marker.
4. **Gerät:** a photo button "Typenschild fotografieren" (after shooting, an optional crop rectangle on the photo; the cropped area is sent to OCR), Messgeräteart toggle, Hersteller/Typ with `<datalist>` from known devices, Fabrik-Nr., Baujahr, Zulassung.
5. **Arbeit:** item 5 checkboxes (+ Sonstige text), item 6 numeric fields, 7 toggle, 8/9 ja/nein buttons, 10 checkboxes and fields (KBS prefilled "BW 489", years prefilled with the current year), Eichtermin date.
6. **Prüfen:** embedded PDF preview + error list with jump links.
7. **Unterschrift:** canvas signature pad (pointer events, clear button) for item 11 (and item 7 if set) + Name in Druckbuchstaben + optional Kunden-E-Mail.
8. **Fertig:** buttons "Drucken (2×)", "An Eichamt senden", "Kopie an Kunden" (only if email given), each with a success/error toast.
- **Einstellungen** (gear icon): header data, Mitarbeiter list, SMTP fields + "Test-Mail senden".
- Drafts autosave via PUT on every step change.

- [ ] Step 1: `signature.js` exports `createSignaturePad(canvas) -> {clear(), isEmpty(), toPNG(): Promise<Blob>}`. Test it manually on phone + tablet.
- [ ] Step 2: Build screens. Manual check: run `python -m app.main`, open `http://<PC-IP>:8080` on the phone, and walk through the whole flow with the synthetic fixture images.
- [ ] Step 3: Commit.

### Task 10: Windows packaging and autostart

**Files:** Create `packaging/build.ps1`, `packaging/install-autostart.ps1`, `packaging/README-Installation.md`

- `build.ps1`: PyInstaller onedir build `Instandsetzer.exe` bundling `web/`, fonts and `SumatraPDF.exe`. Tesseract is installed separately (UB Mannheim installer with `deu`); the app finds it via `TESSERACT_CMD` setting or the default `C:\Program Files\Tesseract-OCR\tesseract.exe`.
- `install-autostart.ps1`: registers a Scheduled Task "Instandsetzer" at logon, opens Windows Firewall TCP 8080 for the private network, creates `C:\Instandsetzer`.
- README (German): installation steps, how to find the PC's IP / bookmark on the phone, how to back up (copy `C:\Instandsetzer`), SMTP settings for Gmail/Outlook app password.
- [ ] Step 1: Build on Windows. Run the exe and confirm `http://localhost:8080` loads and `/api/einstellungen` returns defaults.
- [ ] Step 2: Commit.
