import hashlib
import hmac
import logging

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)


def verify_webhook_signature(
    body: bytes, signature_header: str | None, app_secret: str
) -> bool:
    """Verify Meta's X-Hub-Signature-256 header against the raw request body."""
    if not app_secret:
        logger.warning(
            "CLAUSE_WHATSAPP_APP_SECRET is not set; skipping webhook signature check."
        )
        return True

    if not signature_header or not signature_header.startswith("sha256="):
        return False

    expected = hmac.new(
        app_secret.encode("utf-8"), body, hashlib.sha256
    ).hexdigest()
    provided = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, provided)


class WhatsAppClient:
    """Minimal async client for the Meta WhatsApp Cloud API."""

    def __init__(self, settings: Settings) -> None:
        self.token = settings.whatsapp_token
        self.phone_number_id = settings.whatsapp_phone_number_id
        self.api_version = settings.whatsapp_api_version
        self.base_url = (
            f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}"
        )

    async def send_text(self, to: str, body: str) -> dict:
        """Send a plain text WhatsApp message to an E.164/WhatsApp phone number."""
        if not self.token or not self.phone_number_id:
            raise RuntimeError(
                "WhatsApp credentials missing: set CLAUSE_WHATSAPP_TOKEN and "
                "CLAUSE_WHATSAPP_PHONE_NUMBER_ID."
            )

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"preview_url": False, "body": body},
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                f"{self.base_url}/messages", headers=headers, json=payload
            )
            response.raise_for_status()
            return response.json()
