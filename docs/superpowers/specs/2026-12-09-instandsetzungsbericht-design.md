# Konzept: Instandsetzungsbenachrichtigung digital

Stand: 09.12.2026 · Betrieb: Taxi Auto Zentrale Stuttgart (Instandsetzerkennung BW 489)

## 1. Worum es geht und warum

Wenn ein Taxi oder Mietwagen mit Taxameter oder Wegstreckenzähler in die Werkstatt kommt, wird heute die
„Instandsetzungsbenachrichtigung (gem. § 55 MessEV)“ von Hand auf einem Durchschreibe-Block ausgefüllt. Dafür wird
der Fahrzeugschein kopiert und abgeschrieben und das Typenschild des Geräts abgelesen. Das Original geht ans
Eichamt Fellbach, und der Kunde bekommt den Durchschlag und unterschreibt.

Ziel: Das Abschreiben entfällt. Die Fotos von Fahrzeugschein und Typenschild füllen die Punkte 1 bis 3 automatisch
aus. Der Mitarbeiter trägt nur noch die Arbeit ein (Punkte 4 bis 10), der Kunde unterschreibt mit dem Finger, und der
Bericht wird gedruckt und/oder per E-Mail ans Eichamt geschickt. Manuell geschrieben wird nur, wenn es sein muss.

Vorlage: `Instandsetzungsbenachrichtigung_V1.pdf` (im selben Ordner). Das ist ein reines Bild-PDF ohne Formularfelder.

## 2. Ziele

- Die Fotos von Fahrzeugschein (Zulassungsbescheinigung Teil I) und Typenschild werden ausgelesen und füllen die Felder
  vor. Jeder Wert steht zum Prüfen neben dem Foto und lässt sich mit einem Tipp korrigieren.
- Fahrzeuge, die schon einmal da waren, werden über das Kennzeichen gefunden. Fahrzeug, Halter und Gerät vom letzten
  Besuch werden vorgeschlagen und können durch ein neues Foto überschrieben werden.
- Die Punkte 5 bis 10 werden per Antippen (Kästchen, ja/nein) und Tastatur eingegeben, und zwar ohne Arbeits-Vorlagen.
- Datum, Namenskürzel (pro Mitarbeiter) und das Jahr der Kennzeichnung werden vorausgefüllt.
- Der Kunde unterschreibt auf Handy oder Tablet (Punkte 7 und 11), und zwar nur dort, wo es nötig ist.
- Die App erzeugt eine PDF im Aussehen der Vorlage. Sie kann gedruckt und per Button per E-Mail ans Eichamt geschickt
  werden, optional auch als Kopie an den Kunden.
- Alles liegt in einem Ordner auf dem Werkstatt-PC. Für die Datensicherung reicht es, diesen Ordner zu kopieren.
- Das Layout ist Gelb-Schwarz.

## 3. Nicht-Ziele

- Keine Cloud-KI und kein externer Dienst für die Texterkennung. Kundendaten bleiben in der Werkstatt (Entscheidung Danis).
- Kein Drucken auf den Durchschreibe-Block. Ein normaler Ausdruck reicht dem Eichamt.
- Keine Vorlagen oder Automatiken für die Punkte 5 bis 10.
- Keine Installation einer App auf Handy oder Tablet und kein Zugriff aus dem Internet.

## 4. Anti-Ziele (das wäre ein Fehlschlag, auch wenn es technisch läuft)

- Korrigieren dauert länger als Abschreiben, weil die Erkennung falsche Werte unauffällig einträgt.
- Ein Bericht geht mit falschem oder fehlendem Pflichtfeld raus.
- Daten sind nach einem PC-Problem weg, oder sie liegen verstreut an mehreren Stellen.

## 5. Rahmenbedingungen

- Geräte: Werkstatthandy und Tablet für Fotos und Unterschrift. Dazu ein PC, der ständig läuft, und ein Drucker in der
  Werkstatt. Mehrere Mitarbeiter arbeiten mit, jeder mit eigenem Kürzel.
- Der PC läuft mit **Windows** (bestätigt). Handy und Tablet sind im selben WLAN (Annahme).
- E-Mail: Der Anbieter ist noch offen. Deshalb wird der Versand allgemein über SMTP gebaut (Server, Port, Benutzer,
  Passwort/App-Passwort in den Einstellungen, mit Test-Button). Das funktioniert mit GMX, Web.de, Telekom, IONOS und
  eigenen Servern, mit App-Passwort auch bei Gmail und Outlook *(meine Entscheidung)*.
- Texterkennung: „nur auf dem Gerät“ heißt nur innerhalb der Werkstatt ohne externen Dienst. Sie läuft auf dem
  Werkstatt-PC (von Danis mit Weg A bestätigt).
- Rechtlicher Rahmen: § 55 MessEV und § 38 MessEG. Inhalt und Reihenfolge des Formulars bleiben wie in der Vorlage.

## 6. Lösungswege

| Weg | Kurz | Vorteile | Nachteile |
|---|---|---|---|
| **A (gewählt)** | Web-App mit Server auf dem Werkstatt-PC, Handy und Tablet nutzen den Browser im WLAN | nichts zu installieren auf den Geräten; eine Datenablage; Erkennung auf dem PC ist stärker; Drucken und E-Mail direkt vom PC | der PC muss laufen; die Kamera im Browser braucht HTTPS im lokalen Netz |
| B | Android-App mit Erkennung auf dem Handy und Abgleich mit dem PC | gute Erkennung auf dem Gerät, funktioniert auch ohne PC | zwei Programme; Installation und Updates auf jedem Gerät |
| C | Reines PC-Programm | einfach | Fotos müssen umständlich übertragen werden, und die Unterschrift erfolgt am PC |

Danis hat sich für **A** entschieden.

## 7. Was entschieden ist

### Ablauf in der App
1. **Anmelden** über das Mitarbeiterkürzel (Auswahl, optional mit PIN). Das Kürzel kommt in Punkt 4.
2. **Neuer Bericht:** Kennzeichen eingeben oder Fahrzeugschein fotografieren.
   - Bekanntes Kennzeichen: Die Daten vom letzten Besuch werden vorgeschlagen.
3. **Fahrzeugschein-Foto:** Ausgelesen werden Kennzeichen (Feld A), FIN (Feld E) und der Halter als Verwender
   (Felder C.1.1, C.1.2, C.1.3). Unsichere Werte werden markiert.
4. **Typenschild-Foto:** Ausgelesen werden Messgeräteart (Taxameter oder Wegstreckenzähler), Hersteller, Typ, Fabrik-Nr.,
   Baujahr und Zulassung/Baumusterprüfbescheinigung. Für Hersteller und Typ gibt es eine Auswahlliste mit bekannten
   Geräten, die mit jedem Bericht wächst.
5. **Arbeit eintragen:** Punkt 5 als Kästchen mit Freitext für Sonstiges, Punkt 6 als Zahlenfelder, Punkte 8 und 9
   als ja/nein, Punkt 10 als Kästchen mit Aufbringungsort, Jahr und DE-M-Nummer, dazu der vereinbarte Eichtermin.
   Die Kennnummer bei Punkt 10 ist fest **BW 489** und steht in den Einstellungen (Antwort Danis).
   Punkt 7 ist ein Schalter „Verspätete Eichung“, den der Mitarbeiter selbst setzt. Die App rechnet keine Eichfrist aus
   *(meine Entscheidung, passend zu „5–10 manuell“)*. Ist er gesetzt, wird eine zweite Unterschrift für Punkt 7 verlangt.
   Punkt 10 bildet alle Elemente der Vorlage ab: das Kästchen „Instandsetzerkennzeichen angebracht“ mit Aufbringungsort,
   die Jahresangabe im Eichkennzeichen (Raute), das Jahr der Kennzeichnung mit der Kennnummer KBS (DE-M), und das
   Kästchen „Sicherungszeichen ersetzt an“ mit Ort *(meine Entscheidung)*.
6. **Prüfen:** eine Vorschau der fertigen PDF, in der fehlende Pflichtfelder rot markiert sind.
   Pflichtfelder *(meine Entscheidung, bewusst knapp, damit echte Aufträge nie blockiert werden)*: Messgeräteart,
   Hersteller, Typ, Fabrik-Nr., Kennzeichen, FIN, Verwender (Name und Anschrift), Datum und Kürzel, mindestens ein Grund in
   Punkt 5, Punkt 8 und 9 beantwortet, Unterschrift und Name bei Punkt 11 (und bei Punkt 7, wenn gesetzt). Die FIN
   ist **immer Pflicht** (Danis). Alles Übrige ist optional. Bei leeren optionalen Feldern erscheint nur ein Hinweis.
7. **Unterschrift des Kunden** mit dem Finger, für Punkt 11 und bei Bedarf für Punkt 7, dazu der Name in Druckbuchstaben.
8. **Abschließen:** Drucken (zwei Exemplare: Eichamt und Kunde), „An Eichamt senden“ per E-Mail und optional eine
   Kopie an den Kunden. Ein abgeschlossener Bericht wird nicht mehr verändert. Korrekturen laufen über einen neuen Bericht.

### Erkenntnisse aus den Beispielfotos (09.12.2026)
- **Fahrzeugschein:** Er ist meist quer fotografiert, deshalb wird das Bild automatisch gedreht. Das Layout ist genormt
  und fest (A = Kennzeichen, E = FIN, C.1.1–C.1.3 = Halter). Die Schrift ist eine klare Druckschrift, deshalb lohnt sich
  die Erkennung pro Feldbereich. Hier ist gute Erkennung realistisch.
- **Typenschild:** Das ist schwieriger. Es gibt Spiegelungen auf dem Glas, kleine Schrift, abgeschnittene Texte und
  überklebte Stellen (Siegel 0103), und jeder Hersteller hat ein anderes Layout. Deshalb:
  - **DataMatrix-Code** auf dem Schild lesen, wenn vorhanden (z. B. beim WSZ-07). Das geht offline und ist zuverlässig.
  - Muster erkennen: Zulassung `DE-..-M-PTB-....` bzw. `T....`/„Approval Nr.“, Fabrik-Nr. nach „SN:“ oder als
    `nnnnnn/jj`, **Baujahr aus dem Metrologie-Zeichen `M26`** (→ 2026), Konstante `k`.
  - Hersteller und Typ aus der Geräteliste vorschlagen (Startwerte: Semitron, WSZ-07; wird mit jedem Bericht ergänzt).
  - Vor der Erkennung kann man den Bereich zuschneiden oder heranzoomen. Die Kamera nimmt in voller Auflösung auf
    (die Beispiele hatten nur 640×480).
  - Erwartung: Beim Typenschild muss oft ein Feld nachgetragen werden. Eintippen muss deshalb immer schnell möglich sein.

### Ablage auf dem PC (ein Ordner)
```
C:\Instandsetzer\
  Berichte\2026\12\2026-12-09_S-TX-1234_Nr0001.pdf
  Fotos\2026\12\<berichts-id>\fahrzeugschein.jpg, typenschild.jpg
  Daten\instandsetzer.db        (Fahrzeuge, Geräte, Berichte, Mitarbeiter, Einstellungen)
  Einstellungen: Betrieb/Kennung, Eichamt-Adresse und -E-Mail, SMTP-Postfach, Mitarbeiterkürzel
```

### Aussehen
- App-Oberfläche in Gelb-Schwarz (Taxi-Farben), mit großen Tasten für die Bedienung in der Werkstatt und gut lesbar
  bei Werkstattlicht.
- Die PDF folgt dem Aufbau der Vorlage, also Kopf mit Absender, Behörde, Kennungs-Dreieck BW/489, Punkte 1 bis 11.
  Sie bleibt schwarz-weiß, damit der Druck gut aussieht.

## 8. Dem Entwickler überlassen

- Die Technik im Einzelnen, also Programmiersprache, OCR-Bibliothek (lokal, z. B. Tesseract oder PaddleOCR), PDF-Erzeugung
  und Datenbank (z. B. SQLite), solange alles auf Windows läuft und in dem einen Ordner liegt.
- Ob die PDF komplett nachgebaut wird oder ob Text auf den Scan gelegt wird. Beides ist erlaubt, wenn das Ergebnis sauber
  und lesbar ist.
- HTTPS im lokalen Netz, damit die Kamera im Browser freigegeben wird.
- Die Fortlaufende Berichtsnummer und das Schema der Dateinamen.
- Der Autostart des Servers mit Windows.
