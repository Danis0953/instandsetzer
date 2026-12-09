"""Anonymisierte OCR-Texte, nachgebildet nach echten Fotos (keine echten Kundendaten)."""

# Rauschen wie bei Tesseract auf einem quer fotografierten Fahrzeugschein
FAHRZEUGSCHEIN_OCR = """\
PP SDR EUDIDRFERIESCHELVEIRBER SSREIKEOEDESTRL nummer IRRE
ı Zulassungsbescheinigung Teil I KT9.05.2025 5013] AMV000305 2 _blı 1472/5200 180 _
“ FR-8-0-227/26-00068 ||: WVWZZZ1KZ8W123456 5 “r 1555 |
| ala / Regıstracijos huchjımas. I dalıs / Forgalmi engedely. I. Resz / Certifikat 4
| Ga 7 pnes ana Dal” TOYOTA COROLLA 01750 bis Ki B- |
. A Amtliches Kennzeichen | TOYOTA EUROPE (B) 2 0 5 / 5 5 Rl 6 9 1V - R }
| o
| S TX 4711 | |‚|Fz.z.Pers.bef.b. 8 spl. _ "1205/55 R1G 91V ;”
C.1.1 Name oder Firmenname Kombilimous ine . _ — j - =“
| Taxi Muster, Inh. Max |#715/2007*2023/20358 ler pn 2
< 1
FOUMANN e.K. | | EURO6;WLTP;EB;PI/CI;M, N1, N2 *|86*2007/46*0318*10 -
| aan PlEyor-Benzinzn —_—_ _ _ 1\\1617.01.2028 Io Iemmasnso
| 11.3 Anschrift . — " rnit
3 Hauptstraße 12a | _ i SEHE ICHEL | E u RT,
21 70372 Stuttgart) BE | | | KT:
23 X Nächste HU Ges: ER
: R Stuttgart ı Datum: 25.08.2026; LT RUN INN ! ei . . . Fa >
"""

# Zweite Variante: Zeilen aus image_to_data, Kennzeichen mit O statt 0, "Vorname" statt "Anschrift"
FAHRZEUGSCHEIN_OCR_2 = """\
Zulassungsbescheinigung Teil I
FR-S-0-237/26-00069 |: SB1ZB3AEXOE194802
] A Amtliches Kennzeichen pP
FR AK87O _ I|IFz.z.Pers.bef.b. 8 Spl. "1205/55 R16 91V
3 C4.1 Name oder Frmenname | = 5
| Taxi - Muster, Inh. Max | 715/2007*2023/443EB Kara © hr - '
« ‘ k.
| BEISPIEL e.K. | aURO67uLTe ER, BLJcLM NL, N2: 12622007 16*0318*10 - h
) ns
| 'otname(n | 5 0008 36EB = N
“3 Hans-Bunte-Str. 9 en
1 79108 Freiburg im Breisgau| | ko
"""
