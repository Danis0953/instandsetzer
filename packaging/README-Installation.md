# Installation auf dem Werkstatt-PC (Windows)

## 1. Einmalig installieren
1. **Python 3.12** von python.org installieren und dabei „Add python.exe to PATH“ anhaken.
2. **Tesseract** (Texterkennung, läuft offline) installieren: den Installer von UB Mannheim
   (https://github.com/UB-Mannheim/tesseract/wiki) verwenden und bei „Additional language data“
   **German** anhaken. Der Standardpfad `C:\Program Files\Tesseract-OCR` wird automatisch gefunden. Ein anderer Pfad lässt sich nur direkt am PC eintragen: Umgebungsvariable `TESSERACT_CMD` oder `tesseract_cmd` in `C:\Instandsetzer\Daten\einstellungen.json`.
3. Diesen Ordner (das Repository) auf den PC holen, z. B. als ZIP von GitHub, und entpacken.
4. PowerShell im Ordner öffnen und ausführen:
   ```
   powershell -ExecutionPolicy Bypass -File packaging\build.ps1
   ```
5. PowerShell **als Administrator** öffnen und ausführen:
   ```
   powershell -ExecutionPolicy Bypass -File packaging\install-autostart.ps1
   ```
   Am Ende wird die Adresse angezeigt, z. B. `http://192.168.1.20:8080`. Sie steht auch in
   `C:\Instandsetzer\Daten\ADRESSE.txt`.

Das Programm startet danach bei jeder Anmeldung am PC automatisch im Hintergrund.

## 2. Handy und Tablet
- Beide müssen im selben WLAN wie der PC sein.
- Die Adresse im Browser (Chrome oder Safari) öffnen und als Lesezeichen bzw. „Zum Startbildschirm hinzufügen“ speichern.
- Beim ersten Öffnen das eigene Kürzel wählen. Kürzel für alle Kollegen legst du unter ⚙ Einstellungen an.
- Tipp: Wenn der PC eine feste IP im Router bekommt, ändert sich die Adresse nie.

## 3. E-Mail einrichten (⚙ Einstellungen)
| Anbieter | SMTP-Server | Port | Hinweis |
|---|---|---|---|
| GMX | mail.gmx.net | 587 | In GMX unter Einstellungen „POP3/IMAP/SMTP“ freischalten |
| Web.de | smtp.web.de | 587 | ebenso freischalten |
| Telekom (t-online) | securesmtp.t-online.de | 465 | E-Mail-Passwort (nicht Login-Passwort) |
| IONOS | smtp.ionos.de | 587 | |
| Gmail | smtp.gmail.com | 587 | App-Passwort nötig (2-Faktor muss an sein) |
| Outlook / Microsoft 365 | smtp.office365.com | 587 | App-Passwort bzw. SMTP-AUTH vom Admin freigeben lassen |

Danach „Test-Mail an mich senden“ drücken.

## 4. Datensicherung
Alles liegt in **`C:\Instandsetzer`**:
- `Berichte\JJJJ\MM\` – die fertigen PDFs
- `Fotos\JJJJ\MM\<Nr>\` – Fotos von Fahrzeugschein und Typenschild
- `Daten\instandsetzer.db` – Datenbank, `Daten\einstellungen.json` – Einstellungen

Zum Sichern diesen einen Ordner kopieren (z. B. wöchentlich auf einen USB-Stick).

## 5. Drucken
Gedruckt wird auf dem **Windows-Standarddrucker**, immer 2 Exemplare (Eichamt und Kunde).

## Probleme
- Handy findet den PC nicht: Läuft der PC? Gleiches WLAN? Ist das WLAN in Windows als „Privates Netzwerk“ eingestellt?
- Protokoll: `C:\Instandsetzer\Daten\server.log`
