"""
Notification service – SMS confirmations via Twilio.
"""

from __future__ import annotations

import os
import logging

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER", "")


def _get_twilio_client():
    """Lazy-load the Twilio client (only when credentials are set)."""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio credentials not set – SMS will not be sent.")
        return None
    from twilio.rest import Client

    return Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


async def send_sms(to: str, body: str) -> dict:
    """Send an SMS message."""
    client = _get_twilio_client()
    if client is None:
        logger.info("SMS skipped (no Twilio creds): %s → %s", to, body)
        return {"status": "skipped", "reason": "Twilio credentials not configured."}

    try:
        message = client.messages.create(
            body=body,
            from_=TWILIO_PHONE_NUMBER,
            to=to,
        )
        logger.info("SMS sent: sid=%s", message.sid)
        return {"status": "sent", "sid": message.sid}
    except Exception as exc:
        logger.error("SMS failed: %s", exc)
        return {"status": "failed", "error": str(exc)}


async def send_appointment_confirmation(
    patient_phone: str,
    doctor_name: str,
    date_str: str,
    time_str: str,
    appointment_id: int,
) -> dict:
    """Send an appointment booking confirmation SMS."""
    body = (
        f"Your appointment is confirmed!\n"
        f"Doctor: {doctor_name}\n"
        f"Date: {date_str}\n"
        f"Time: {time_str}\n"
        f"Appointment ID: {appointment_id}\n"
        f"– MediVoice Clinic"
    )
    return await send_sms(patient_phone, body)


async def send_cancellation_notice(
    patient_phone: str,
    appointment_id: int,
) -> dict:
    """Send an appointment cancellation SMS."""
    body = (
        f"Your appointment (ID: {appointment_id}) has been cancelled.\n"
        f"If this was a mistake, please call us to re-book.\n"
        f"– MediVoice Clinic"
    )
    return await send_sms(patient_phone, body)
