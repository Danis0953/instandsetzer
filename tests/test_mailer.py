import smtplib
from email import message_from_bytes

import pytest

from app import mailer, printer
from app.mailer import MailConfigError, MailSendError, send_report
from app.models import Settings


class FakeSMTP:
    sent = []
    fail_login = False

    def __init__(self, host, port, timeout=None):
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def ehlo(self):
        pass

    def starttls(self, context=None):
        pass

    def login(self, user, pw):
        if FakeSMTP.fail_login:
            raise smtplib.SMTPAuthenticationError(535, b"bad")

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


@pytest.fixture
def settings():
    return Settings(smtp_host="mail.example.de", smtp_user="werkstatt@example.de", smtp_password="x",
                    absender_email="werkstatt@example.de", eichamt_email="eichamt@example.de")


@pytest.fixture(autouse=True)
def fake_smtp(monkeypatch):
    FakeSMTP.sent, FakeSMTP.fail_login = [], False
    monkeypatch.setattr(mailer.smtplib, "SMTP", FakeSMTP)


def test_send_attaches_pdf(tmp_path, settings):
    pdf = tmp_path / "2026-12-09_FR-AK-870_Nr0001.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    send_report(settings, "eichamt@example.de", pdf, "Instandsetzungsbenachrichtigung FR AK 870 09.12.2026 (BW 489)")
    msg = FakeSMTP.sent[0]
    assert msg["To"] == "eichamt@example.de"
    assert msg["From"] == "werkstatt@example.de"
    assert "FR AK 870" in msg["Subject"]
    att = [p for p in msg.iter_attachments()]
    assert att[0].get_filename() == pdf.name
    assert att[0].get_content() == b"%PDF-1.4 test"


def test_send_without_config_raises_config_error(tmp_path):
    with pytest.raises(MailConfigError) as e:
        send_report(Settings(), "a@b.de", tmp_path / "x.pdf", "s")
    assert "E-Mail" in str(e.value)


def test_send_without_recipient_raises_config_error(tmp_path, settings):
    with pytest.raises(MailConfigError):
        send_report(settings, "", tmp_path / "x.pdf", "s")


def test_auth_error_is_mail_send_error(tmp_path, settings):
    FakeSMTP.fail_login = True
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"x")
    with pytest.raises(MailSendError) as e:
        send_report(settings, "a@b.de", pdf, "s")
    assert "Anmeldung" in str(e.value)


def test_print_command(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(printer.subprocess, "run", lambda cmd, **kw: calls.append(cmd) or type("R", (), {"returncode": 0})())
    exe = tmp_path / "SumatraPDF.exe"
    exe.write_bytes(b"")
    monkeypatch.setattr(printer, "sumatra_path", lambda: exe)
    printer.print_pdf(tmp_path / "a.pdf", copies=2)
    assert calls[0] == [str(exe), "-print-to-default", "-print-settings", "2x", "-silent", str(tmp_path / "a.pdf")]


def test_print_without_sumatra_raises(monkeypatch, tmp_path):
    monkeypatch.setattr(printer, "sumatra_path", lambda: tmp_path / "fehlt.exe")
    with pytest.raises(printer.PrintError):
        printer.print_pdf(tmp_path / "a.pdf")
