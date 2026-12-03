"""Outgoing e-mail. Without SMTP_HOST the message is written to the server log
so password reset still works during local development."""
import logging
import smtplib
import ssl
from email.message import EmailMessage

from mystery import settings

log = logging.getLogger("hartwell.mail")


def send_mail(to: str, subject: str, body: str) -> bool:
    if not settings.SMTP_HOST:
        log.warning("SMTP_HOST not set — e-mail to %s not sent.\nSubject: %s\n%s", to, subject, body)
        print(f"\n[hartwell mail] To: {to}\nSubject: {subject}\n{body}\n", flush=True)
        return False

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        if settings.SMTP_SSL:
            with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, context=ssl.create_default_context(), timeout=15) as s:
                _login_and_send(s, msg)
        else:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as s:
                if settings.SMTP_STARTTLS:
                    s.starttls(context=ssl.create_default_context())
                _login_and_send(s, msg)
        return True
    except (smtplib.SMTPException, OSError):
        log.exception("Could not send e-mail to %s", to)
        return False


def _login_and_send(server: smtplib.SMTP, msg: EmailMessage) -> None:
    if settings.SMTP_USER:
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
    server.send_message(msg)
