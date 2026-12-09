"""Typenschild von Taxameter / Wegstreckenzähler: Text + DataMatrix -> Felder."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from collections import Counter

from .engine import decode_datamatrix, ocr_passes

HERSTELLER = ["Semitron", "Kienzle", "Hale", "Digitax", "Centrodyne", "Taxitronic"]

_ZUL_DE = re.compile(r"DE[-\s]?\d{2}[-\s]?M[I1]?\d*[-\s]?PTB[-\s]?\d{3,4}", re.I)
_ZUL_APPROVAL = re.compile(r"(?:Approval|Zulassung)\s*(?:Nr|No)?\.?\s*:?\s*([T7]\d{4,6})", re.I)
_SN = re.compile(r"\b(?:SN|S/N|Serien?-?Nr\.?|Fabrik-?Nr\.?)\s*:?\s*(\d{5,10})", re.I)
_SN_YEAR = re.compile(r"\b(\d{5,8}/\d{2})\b")
_M_YEAR = re.compile(r"\bM(\d{2})\b")
_LONG_NUM = re.compile(r"\b(\d{6,10})\b")


@dataclass
class GeraetFelder:
    messgeraeteart: str = ""
    hersteller: str = ""
    typ: str = ""
    fabrik_nr: str = ""
    baujahr: str = ""
    zulassung: str = ""
    unsicher: list[str] = field(default_factory=list)


def _norm(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", s.upper())


def _match_known(text: str, known: list[tuple[str, str]]) -> tuple[str, str]:
    up = text.upper()
    flat = _norm(text)
    hersteller, typ = "", ""
    # längste Typbezeichnung zuerst, damit "WSZ-07" vor "WSZ" gewinnt
    for h, t in sorted(known, key=lambda x: -len(x[1])):
        if t and len(_norm(t)) >= 3 and re.search(r"(?<![A-Z0-9])" + re.escape(t.upper()) + r"(?![A-Z0-9])", up):
            typ = t
            hersteller = hersteller or h
            break
    if not typ:
        m = re.search(r"\bWSZ[-\s]?\d{1,3}\b", up)
        if m:
            typ = m.group(0).replace(" ", "-")
    for h in HERSTELLER + [h for h, _ in known if h]:
        if _norm(h) and _norm(h) in flat:
            hersteller = h
            break
    return hersteller, typ


def parse_typenschild(text: str, datamatrix: list[str], known: list[tuple[str, str]]) -> GeraetFelder:
    text = text or ""
    g = GeraetFelder()
    unsicher: set[str] = set()

    g.hersteller, g.typ = _match_known(text, known)

    m = _ZUL_DE.search(text)
    if m:
        g.zulassung = re.sub(r"\s", "-", m.group(0).upper()).replace("M1", "MI")
    else:
        m = _ZUL_APPROVAL.search(text)
        if m:
            z = m.group(1)
            if z[0] == "7":  # OCR liest T oft als 7
                z = "T" + z[1:]
                unsicher.add("zulassung")
            g.zulassung = z

    m = _SN.search(text) or _SN_YEAR.search(text)
    if m:
        g.fabrik_nr = m.group(1)
    else:
        cands = [n for n in _LONG_NUM.findall(text) if not g.zulassung or n not in g.zulassung]
        if cands:
            g.fabrik_nr = cands[0]
            unsicher.add("fabrik_nr")

    # DataMatrix ist zuverlässiger als die Texterkennung
    for dm in datamatrix:
        digits = re.search(r"\d{5,10}", dm)
        if digits:
            suffix = g.fabrik_nr.split("/", 1)[1] if "/" in g.fabrik_nr else ""
            g.fabrik_nr = digits.group(0) + (f"/{suffix}" if suffix else "")
            unsicher.discard("fabrik_nr")
            break

    m = _M_YEAR.search(text)
    if m:
        g.baujahr = f"20{m.group(1)}"
    elif "/" in g.fabrik_nr:
        g.baujahr = f"20{g.fabrik_nr.split('/')[1]}"

    if "WSZ" in text.upper() or "WEGSTRECKENZ" in text.upper():
        g.messgeraeteart = "Wegstreckenzähler"
    else:
        g.messgeraeteart = "Taxameter"
        if "TAXAMETER" not in text.upper():
            unsicher.add("messgeraeteart")

    for name in ("hersteller", "typ", "fabrik_nr", "baujahr", "zulassung"):
        if not getattr(g, name):
            unsicher.add(name)
    g.unsicher = sorted(unsicher)
    return g


_FIELDS = ("hersteller", "typ", "fabrik_nr", "baujahr", "zulassung")


def merge_passes(results: list[GeraetFelder]) -> GeraetFelder:
    """Pro Feld der häufigste Wert über alle Lesedurchgänge. Uneinig oder nur einmal gefunden = unsicher."""
    if not results:
        return parse_typenschild("", [], [])
    out = GeraetFelder()
    unsicher: set[str] = set()
    for name in _FIELDS:
        values = [getattr(r, name) for r in results if getattr(r, name)]
        if not values:
            unsicher.add(name)
            continue
        counts = Counter(values).most_common()
        setattr(out, name, counts[0][0])
        winners_unsure = all(name in r.unsicher for r in results if getattr(r, name) == counts[0][0])
        if len(counts) > 1 or (counts[0][1] < 2 and len(results) > 1) or winners_unsure:
            unsicher.add(name)
    arten = Counter(r.messgeraeteart for r in results)
    out.messgeraeteart = "Wegstreckenzähler" if arten.get("Wegstreckenzähler") else "Taxameter"
    if all("messgeraeteart" in r.unsicher for r in results):
        unsicher.add("messgeraeteart")
    out.unsicher = sorted(unsicher)
    return out


def read_typenschild(img_bytes: bytes, known: list[tuple[str, str]]) -> GeraetFelder:
    dm = decode_datamatrix(img_bytes)
    return merge_passes([parse_typenschild(t, dm, known) for t in ocr_passes(img_bytes)])
