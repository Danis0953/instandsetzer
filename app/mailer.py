"""E-Mail-Versand über ein beliebiges SMTP-Postfach."""
from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from .models import Settings


class MailConfigError(Exception):
    pass


class MailSendError(Exception):
    pass


BODY = ("Sehr geehrte Damen und Herren,\n\n"
        "anbei erhalten Sie die Instandsetzungsbenachrichtigung gemäß § 55 MessEV.\n\n"
        "Mit freundlichen Grüßen\n{absender}\n")


def _check(s: Settings, to: str) -> None:
    if not s.smtp_host or not s.smtp_user:
        raise MailConfigError("E-Mail ist noch nicht eingerichtet. Bitte in den Einstellungen Postfach und Zugangsdaten eintragen.")
    if not to or "@" not in to:
        raise MailConfigError("Keine gültige E-Mail-Adresse für den Empfänger hinterlegt.")


def _connect(s: Settings) -> smtplib.SMTP:
    ctx = ssl.create_default_context()
    if s.smtp_port == 465:
        return smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=30, context=ctx)
    smtp = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=30)
    return smtp


def _send(s: Settings, msg: EmailMessage) -> None:
    try:
        with _connect(s) as smtp:
            smtp.ehlo()
            if s.smtp_port != 465 and s.smtp_starttls:
                smtp.starttls(context=ssl.create_default_context())
                smtp.ehlo()
            smtp.login(s.smtp_user, s.smtp_password)
            smtp.send_message(msg)
    except smtplib.SMTPAuthenticationError as e:
        raise MailSendError("Anmeldung am E-Mail-Postfach fehlgeschlagen. Benutzer oder Passwort (bei Gmail/Outlook: App-Passwort) prüfen.") from e
    except (smtplib.SMTPException, OSError) as e:
        raise MailSendError(f"E-Mail konnte nicht gesendet werden: {e}") from e


def send_report(s: Settings, to: str, pdf_path: Path, betreff: str) -> None:
    _check(s, to)
    msg = EmailMessage()
    msg["From"] = s.absender_email or s.smtp_user
    msg["To"] = to
    msg["Subject"] = betreff
    msg.set_content(BODY.format(absender=(s.absender[0] if s.absender else "")))
    msg.add_attachment(Path(pdf_path).read_bytes(), maintype="application", subtype="pdf",
                       filename=Path(pdf_path).name)
    _send(s, msg)


def test_connection(s: Settings) -> None:
    """Schickt eine Test-Mail an das eigene Postfach."""
    to = s.absender_email or s.smtp_user
    _check(s, to)
    msg = EmailMessage()
    msg["From"] = to
    msg["To"] = to
    msg["Subject"] = "Instandsetzer: Test-Mail"
    msg.set_content("Der E-Mail-Versand aus dem Instandsetzer-Programm funktioniert.")
    _send(s, msg)


test_connection.__test__ = False  # kein pytest-Test
