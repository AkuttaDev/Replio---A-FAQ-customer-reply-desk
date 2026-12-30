"""Sends email. EMAIL_MODE=console (default) prints the email in the terminal,
so verification works offline and in demos. EMAIL_MODE=smtp sends it for real."""
import os
import smtplib
from email.message import EmailMessage


class MailError(Exception):
    """The email could not be sent."""


def send_email(to, subject, body):
    if os.getenv("EMAIL_MODE", "console").lower() != "smtp":
        print(f"\n--- EMAIL (console mode) ---\nTo: {to}\nSubject: {subject}\n\n{body}\n----------------------------\n")
        return

    host = os.getenv("SMTP_HOST")
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    if not (host and user and password):
        raise MailError("Email is not configured (SMTP_HOST, SMTP_USER and SMTP_PASSWORD are needed).")

    message = EmailMessage()
    message["From"] = os.getenv("MAIL_FROM", user)
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587")), timeout=15) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(message)
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        raise MailError("Could not send the email right now.") from exc
