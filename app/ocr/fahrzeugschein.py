"""Fahrzeugschein (Zulassungsbescheinigung Teil I): Text -> Felder."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .engine import VIN_CHARS, ocr_box, prepare_document, words_with_boxes

_VIN_MAP = str.maketrans({"O": "0", "Q": "0", "I": "1"})
_KZ = re.compile(r"\b([A-ZÄÖÜ]{1,3})[ -]([A-Z]{1,2})[ -]?([0-9OIl]{1,4}[EH]?)(?![\w/-])")
_KZ_DIGITS = str.maketrans({"O": "0", "I": "1", "l": "1"})
_PLZ = re.compile(r"\b(\d{5})\s+([A-ZÄÖÜ][\wäöüßÄÖÜ.\- ]*[\wäöüß.])")
_STREET = re.compile(r"([A-ZÄÖÜ][\wäöüßÄÖÜ.\- ]*?\s?\d{1,4}\s?[a-zA-Z]?)\b")


@dataclass
class FahrzeugFelder:
    kennzeichen: str = ""
    fin: str = ""
    verwender_name: str = ""
    verwender_anschrift: str = ""
    unsicher: list[str] = field(default_factory=list)


def fix_fin(s: str) -> str:
    return s.upper().translate(_VIN_MAP)


def _find_fin(text: str) -> tuple[str, bool]:
    exact, near = [], []
    for tok in re.findall(r"[A-Z0-9]{15,20}", text.upper()):
        if not (re.search(r"\d", tok) and re.search(r"[A-Z]", tok)):
            continue
        cand = fix_fin(tok)
        (exact if len(cand) == 17 else near).append(cand)
    if exact:
        return exact[0], True
    if near:
        return near[0], False
    return "", False


def _find_kennzeichen(lines: list[str]) -> str:
    # nur ab der Zeile "Kennzeichen" suchen (davor steht z. B. die Dokumentnummer FR-S-0-237/...)
    start = next((i for i, l in enumerate(lines) if "kennzeichen" in l.lower()), 0)
    for l in lines[start:start + 4]:
        for part in re.split(r"[|\[\]]", l):
            m = _KZ.search(part.strip())
            if m:
                num = m.group(3)
                num = num[:-1].translate(_KZ_DIGITS) + num[-1] if num[-1] in "EH" else num.translate(_KZ_DIGITS)
                if re.fullmatch(r"\d{1,4}[EH]?", num):
                    return f"{m.group(1)} {m.group(2)} {num}"
    return ""


def _clean_cell(line: str) -> str:
    """Nimmt den linken Teil der Zeile (Spalte C.1) ohne Tabellenrauschen."""
    part = re.split(r"[|#)]", line.strip().lstrip("|").strip())[0]
    part = re.sub(r"^[^A-Za-zÄÖÜäöü0-9]+", "", part)
    part = re.sub(r"^\d{1,2}\s+(?=\D)", "", part)  # Zeilennummern wie "3 "
    return part.strip(" ,_-—")


def _block(lines: list[str], start_pat: str, stop_pat: str) -> list[str]:
    out, inside = [], False
    for l in lines:
        if not inside and re.search(start_pat, l, re.I):
            inside = True
            continue
        if inside:
            if re.search(stop_pat, l, re.I):
                break
            out.append(l)
    return out


_NAME_START = r"Name oder|F[ir]*menname|C\.?\d?\.1\.1"
_NAME_STOP = r"Anschrift|C\.1\.3|\d1\.3|[or]tname"
_STREET_LIKE = re.compile(r"[a-zäöüß.]\s?\d{1,4}\s?[a-z]?$")


def _find_name(lines: list[str]) -> str:
    parts = []
    for l in _block(lines, _NAME_START, _NAME_STOP):
        c = _clean_cell(l)
        if _STREET_LIKE.search(re.sub(r"\s+[a-z]{1,2}$", "", c)):
            break  # Straßenzeile erreicht
        # Namenszeilen beginnen mit Großbuchstaben; kleingeschriebenes ist Rauschen aus anderen Spalten
        if sum(ch.isalpha() for ch in c) >= 3 and c[:1].isupper():
            parts.append(c)
        if len(parts) == 3:
            break
    return " ".join(parts)


def _find_anschrift(lines: list[str]) -> str:
    start = next((i for i, l in enumerate(lines) if re.search(_NAME_START, l, re.I)), 0)
    street, plz = "", ""
    for l in lines[start + 1:]:
        c = _clean_cell(l)
        m = _PLZ.search(c)
        if m:
            plz = f"{m.group(1)} {m.group(2).strip()}"
            break
        if re.search(r"\d", c) and sum(ch.isalpha() for ch in c) >= 4 and c[:1].isupper():
            sm = _STREET.search(c)
            if sm:
                street = sm.group(1).strip()
    return "\n".join(x for x in (street, plz) if x)


def parse_fahrzeugschein(text: str) -> FahrzeugFelder:
    lines = [l for l in (text or "").splitlines() if l.strip()]
    f = FahrzeugFelder()
    f.fin, fin_ok = _find_fin(text or "")
    f.kennzeichen = _find_kennzeichen(lines)
    f.verwender_name = _find_name(lines)
    f.verwender_anschrift = _find_anschrift(lines)
    if not fin_ok:
        f.unsicher.append("fin")
    for name in ("kennzeichen", "verwender_name"):
        if not getattr(f, name):
            f.unsicher.append(name)
    if f.verwender_anschrift.count("\n") != 1:
        f.unsicher.append("verwender_anschrift")
    return f


def read_fahrzeugschein(img_bytes: bytes) -> FahrzeugFelder:
    work = prepare_document(img_bytes)
    text, words = words_with_boxes(work)
    f = parse_fahrzeugschein(text)
    # FIN-Kandidaten noch einmal nur mit zulässigen FIN-Zeichen lesen
    for word, box in words:
        tok = re.sub(r"[^A-Z0-9]", "", word.upper())
        if 15 <= len(tok) <= 20 and re.search(r"\d", tok) and re.search(r"[A-Z]", tok):
            again = fix_fin(ocr_box(work, box, VIN_CHARS))
            if len(again) == 17:
                f.fin = again
                if "fin" in f.unsicher:
                    f.unsicher.remove("fin")
                break
    return f
