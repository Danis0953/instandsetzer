"""Erzeugt synthetische Testbilder (keine echten Fotos im Repository)."""
import io

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def _font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def _to_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=90)
    return buf.getvalue()


def fahrzeugschein_image(rotate: int = 0) -> bytes:
    img = Image.new("RGB", (2000, 1300), (214, 236, 214))
    d = ImageDraw.Draw(img)
    small, big = _font(28), _font(46)
    y = 60
    d.text((60, y), "Zulassungsbescheinigung Teil I (Fahrzeugschein)", fill="black", font=big)
    rows = [
        ("A Amtliches Kennzeichen", "S TX 4711"),
        ("E", "WVWZZZ1KZ8W123456"),
        ("C.1.1 Name oder Firmenname", "Taxi Muster GmbH"),
        ("C.1.3 Anschrift", "Hauptstraße 12a"),
        ("", "70372 Stuttgart"),
    ]
    y = 220
    for label, value in rows:
        d.text((60, y), label, fill=(60, 90, 60), font=small)
        d.text((60, y + 40), value, fill="black", font=big)
        y += 180
    if rotate:
        img = img.rotate(rotate, expand=True, fillcolor=(80, 80, 80))
    return _to_bytes(img)


def typenschild_image() -> bytes:
    img = Image.new("RGB", (1600, 500), (20, 20, 20))
    d = ImageDraw.Draw(img)
    d.rectangle((40, 40, 1560, 460), fill=(235, 235, 235))
    f = _font(52)
    d.text((80, 80), "SEMITRON SN: 2649309 P6S2", fill="black", font=f)
    d.text((80, 200), "M26 0122 Approval Nr. T11204", fill="black", font=f)
    d.text((80, 320), "k = 500 ... 110000 I/km", fill="black", font=f)
    return _to_bytes(img)
