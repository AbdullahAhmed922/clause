from pydantic import BaseModel


class IncomingMessage(BaseModel):
    """Normalized incoming WhatsApp message extracted from a Meta webhook payload."""

    msg_id: str
    sender_phone: str
    phone_number_id: str = ""
    msg_type: str
    text: str | None = None
    media_id: str | None = None
    timestamp: str | None = None


def _extract_text(msg: dict, msg_type: str) -> str | None:
    if msg_type == "text":
        return msg.get("text", {}).get("body")
    if msg_type == "interactive":
        interactive = msg.get("interactive", {})
        itype = interactive.get("type")
        if itype == "button_reply":
            return interactive.get("button_reply", {}).get("title")
        if itype == "list_reply":
            return interactive.get("list_reply", {}).get("title")
    if msg_type == "button":
        return msg.get("button", {}).get("text")
    return None


def _extract_media_id(msg: dict, msg_type: str) -> str | None:
    if msg_type in {"audio", "image", "document", "video"}:
        return msg.get(msg_type, {}).get("id")
    return None


def parse_whatsapp_webhook(payload: dict) -> list[IncomingMessage]:
    """Extract normalized messages from a Meta WhatsApp Cloud API webhook payload."""
    parsed: list[IncomingMessage] = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            phone_number_id = value.get("metadata", {}).get("phone_number_id", "")

            for msg in value.get("messages", []):
                msg_id = msg.get("id")
                sender = msg.get("from")
                msg_type = msg.get("type", "unknown")
                if not msg_id or not sender:
                    continue

                parsed.append(
                    IncomingMessage(
                        msg_id=msg_id,
                        sender_phone=sender,
                        phone_number_id=phone_number_id,
                        msg_type=msg_type,
                        text=_extract_text(msg, msg_type),
                        media_id=_extract_media_id(msg, msg_type),
                        timestamp=msg.get("timestamp"),
                    )
                )

    return parsed
