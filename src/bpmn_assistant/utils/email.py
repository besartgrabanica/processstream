import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib
from dotenv import load_dotenv

from bpmn_assistant.config import logger


async def send_email(to_email: str, subject: str, body_html: str, body_text: str = "") -> None:
    """
    Send an email via SMTP. No-ops (with a log line) if SMTP isn't configured,
    and never raises back to the caller on failure - email is best-effort,
    fire-and-forget (intended to be called via FastAPI's BackgroundTasks).
    """
    load_dotenv(override=True)

    host = os.getenv("SMTP_HOST")
    user = os.getenv("SMTP_USER")

    if not host or not user:
        logger.info(f"[Email skipped - SMTP not configured] To: {to_email} | Subject: {subject}")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = os.getenv("SMTP_FROM", user)
    message["To"] = to_email

    if body_text:
        message.attach(MIMEText(body_text, "plain"))
    message.attach(MIMEText(body_html, "html"))

    try:
        await aiosmtplib.send(
            message,
            hostname=host,
            port=int(os.getenv("SMTP_PORT", "587")),
            username=user,
            password=os.getenv("SMTP_PASSWORD"),
            start_tls=os.getenv("SMTP_TLS", "true").lower() == "true",
        )
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
