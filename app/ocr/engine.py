"""Bildvorverarbeitung und Texterkennung (offline, Tesseract)."""
from __future__ import annotations

import os
import shutil

import cv2
import numpy as np
import pytesseract

_ROTATIONS = [None, cv2.ROTATE_90_CLOCKWISE, cv2.ROTATE_180, cv2.ROTATE_90_COUNTERCLOCKWISE]
_DEFAULT_WIN = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
TIMEOUT = 20  # Sekunden je Tesseract-Aufruf; danach gilt der Durchgang als gescheitert


def configure(tesseract_cmd: str = "") -> None:
    """Setzt den Pfad zu tesseract (Einstellung, Umgebungsvariable oder Windows-Standard)."""
    cmd = tesseract_cmd or os.environ.get("TESSERACT_CMD", "")
    if not cmd and not shutil.which("tesseract") and os.path.exists(_DEFAULT_WIN):
        cmd = _DEFAULT_WIN
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd


def decode_image(img_bytes: bytes) -> np.ndarray:
    arr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Bild konnte nicht gelesen werden")
    return img


def _scale(img: np.ndarray, long_side: int) -> np.ndarray:
    h, w = img.shape[:2]
    f = long_side / max(h, w)
    interp = cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA
    return cv2.resize(img, None, fx=f, fy=f, interpolation=interp)


def binarize(img: np.ndarray) -> np.ndarray:
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    return cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 51, 25)


def _score(img: np.ndarray, psm: int = 6) -> float:
    """Summe der Konfidenzen erkannter Wörter mit mindestens 3 Zeichen."""
    try:
        data = pytesseract.image_to_data(img, lang="deu", config=f"--psm {psm}",
                                         output_type=pytesseract.Output.DICT, timeout=TIMEOUT)
    except RuntimeError:  # Zeitüberschreitung
        return 0.0
    total = 0.0
    for word, conf in zip(data["text"], data["conf"]):
        w = word.strip()
        if len(w) >= 3 and sum(c.isalnum() for c in w) >= 3 and float(conf) > 0:
            total += float(conf)
    return total


def _clahe_gray(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)


def best_rotation(img: np.ndarray, sparse: bool = False) -> np.ndarray:
    """sparse=True: verstreute Texte (Typenschild), bewertet mit psm 11 auf Graubild."""
    small = _scale(img, 1600 if sparse else 1400)
    small = _clahe_gray(small) if sparse else binarize(small)
    best, best_score = None, -1.0
    for rot in _ROTATIONS:
        cand = small if rot is None else cv2.rotate(small, rot)
        s = _score(cand, 11 if sparse else 6)
        if s > best_score:
            best, best_score = rot, s
    return img if best is None else cv2.rotate(img, best)


VIN_CHARS = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"


def prepare_document(img_bytes: bytes) -> np.ndarray:
    """Gedrehtes Papier mit Hintergrundmuster (Fahrzeugschein): aufrichten, skalieren, binarisieren."""
    return binarize(_scale(best_rotation(decode_image(img_bytes)), 3000))


def words_with_boxes(work: np.ndarray) -> tuple[str, list[tuple[str, tuple[int, int, int, int]]]]:
    """Text (Zeilen) und Wörter mit Rahmen (x, y, w, h)."""
    d = pytesseract.image_to_data(work, lang="deu", config="--psm 6", output_type=pytesseract.Output.DICT,
                                  timeout=TIMEOUT * 2)
    words, lines, key, cur = [], [], None, []
    for i, t in enumerate(d["text"]):
        k = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        if k != key and cur:
            lines.append(" ".join(cur))
            cur = []
        key = k
        if t.strip():
            cur.append(t)
            words.append((t, (d["left"][i], d["top"][i], d["width"][i], d["height"][i])))
    if cur:
        lines.append(" ".join(cur))
    return "\n".join(lines), words


def ocr_box(work: np.ndarray, box: tuple[int, int, int, int], whitelist: str) -> str:
    """Liest einen Ausschnitt erneut, nur mit erlaubten Zeichen (eine Zeile)."""
    x, y, w, h = box
    pad = max(6, h // 2)
    crop = work[max(0, y - pad): y + h + pad, max(0, x - pad): x + w + pad]
    cfg = f"--psm 7 -c tessedit_char_whitelist={whitelist}"
    try:
        return pytesseract.image_to_string(crop, lang="eng", config=cfg, timeout=TIMEOUT).strip().replace(" ", "")
    except RuntimeError:
        return ""


def ocr_text(img_bytes: bytes, mode: str = "dokument") -> str:
    """mode "dokument": Fahrzeugschein. mode "schild": Typenschild mit Spiegelungen, verstreute Texte."""
    if mode == "dokument":
        return words_with_boxes(prepare_document(img_bytes))[0]
    return "\n".join(ocr_passes(img_bytes))


def ocr_passes(img_bytes: bytes) -> list[str]:
    """Typenschild: mehrere Lesedurchgänge mit verschiedener Vorverarbeitung.
    Die Ergebnisse werden später pro Feld abgestimmt."""
    img = best_rotation(decode_image(img_bytes), sparse=True)
    variants = [
        img,
        cv2.cvtColor(img, cv2.COLOR_BGR2GRAY),
        _clahe_gray(img),
        _scale(img, 1600),
        _clahe_gray(_scale(img, 2000)),
    ]
    texts = []
    for v in variants:
        try:
            texts.append(pytesseract.image_to_string(v, lang="deu", config="--psm 11", timeout=TIMEOUT))
        except RuntimeError:  # Zeitüberschreitung: diesen Durchgang auslassen
            continue
    return texts


def decode_datamatrix(img_bytes: bytes) -> list[str]:
    try:
        from pylibdmtx.pylibdmtx import decode
    except Exception:  # Bibliothek fehlt: kein DataMatrix, kein Absturz
        return []
    img = decode_image(img_bytes)
    gray = cv2.cvtColor(_scale(img, 1600) if max(img.shape[:2]) > 1600 else img, cv2.COLOR_BGR2GRAY)
    try:
        return [r.data.decode("utf-8", "replace") for r in decode(gray, timeout=4000, max_count=3)]
    except Exception:
        return []
