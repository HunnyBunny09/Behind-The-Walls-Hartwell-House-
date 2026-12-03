"""Outgoing e-mail (password reset only).

Mail is sent only when the player added an e-mail address and app password in
the first-run pop-up (or a developer set SMTP_* in .env). Otherwise password
reset is switched off. Developers may set MAIL_TO_CONSOLE=1 to print reset
mails in the terminal instead.
"""
import logging
import smtplib
import ssl
from email.message import EmailMessage

from twenty import settings

log = logging.getLogger("hartwell.mail")

# The mail server is guessed from the address; "Other provider" lets the player type it.
PROVIDERS = {
    "gmail.com": ("smtp.gmail.com", 587, "Gmail"),
    "googlemail.com": ("smtp.gmail.com", 587, "Gmail"),
    "outlook.com": ("smtp-mail.outlook.com", 587, "Outlook"),
    "hotmail.com": ("smtp-mail.outlook.com", 587, "Outlook"),
    "live.com": ("smtp-mail.outlook.com", 587, "Outlook"),
    "msn.com": ("smtp-mail.outlook.com", 587, "Outlook"),
    "yahoo.com": ("smtp.mail.yahoo.com", 465, "Yahoo"),
    "ymail.com": ("smtp.mail.yahoo.com", 465, "Yahoo"),
}


def guess_provider(email: str) -> dict | None:
    domain = (email or "").rsplit("@", 1)[-1].strip().lower()
    found = PROVIDERS.get(domain)
    if not found:
        return None
    host, port, name = found
    return {"host": host, "port": port, "name": name}


def reset_enabled() -> bool:
    return settings.smtp_settings() is not None or settings.MAIL_TO_CONSOLE


def _message(sender: str, to: str, subject: str, body: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    return msg


def send_with(config: dict, to: str, subject: str, body: str) -> None:
    """Send using an explicit SMTP config. Raises smtplib/OSError on failure."""
    msg = _message(config["from"], to, subject, body)
    context = ssl.create_default_context()
    if config.get("ssl") or int(config["port"]) == 465:
        with smtplib.SMTP_SSL(config["host"], int(config["port"]), context=context, timeout=20) as server:
            if config.get("user"):
                server.login(config["user"], config["password"])
            server.send_message(msg)
    else:
        with smtplib.SMTP(config["host"], int(config["port"]), timeout=20) as server:
            if config.get("starttls", True):
                server.starttls(context=context)
            if config.get("user"):
                server.login(config["user"], config["password"])
            server.send_message(msg)


def send_mail(to: str, subject: str, body: str) -> bool:
    config = settings.smtp_settings()
    if not config:
        if settings.MAIL_TO_CONSOLE:
            print(f"\n[hartwell mail] To: {to}\nSubject: {subject}\n{body}\n", flush=True)
        return False
    try:
        send_with(config, to, subject, body)
        return True
    except (smtplib.SMTPException, OSError) as exc:
        log.warning("Could not send e-mail: %s", type(exc).__name__)
        return False
