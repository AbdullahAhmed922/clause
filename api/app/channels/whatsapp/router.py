import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response

from app.channels.whatsapp.client import WhatsAppClient, verify_webhook_signature
from app.channels.whatsapp.schemas import IncomingMessage, parse_whatsapp_webhook
from app.core.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks/whatsapp", tags=["whatsapp"])


async def _handle_message(
    agent, wa_client: WhatsAppClient, msg: IncomingMessage
) -> None:
    """Run ClauseAgent in the background and send the reply back on WhatsApp."""
    try:
        if not msg.text:
            logger.info(
                "Unsupported WhatsApp message type=%s from=%s",
                msg.msg_type,
                msg.sender_phone,
            )
            await wa_client.send_text(
                msg.sender_phone,
                "Right now I can only read text messages. Please type your question!",
            )
            return

        thread_id = f"wa:{msg.sender_phone}"
        reply = await agent.ask(msg.text, thread_id=thread_id)
        await wa_client.send_text(msg.sender_phone, reply.answer)
    except Exception:
        logger.exception(
            "Failed to process WhatsApp message msg_id=%s from=%s",
            msg.msg_id,
            msg.sender_phone,
        )


@router.get("")
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> Response:
    """Meta webhook verification handshake."""
    settings = get_settings()
    if (
        settings.whatsapp_verify_token
        and hub_mode == "subscribe"
        and hub_verify_token == settings.whatsapp_verify_token
    ):
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Webhook verification failed")


@router.post("")
async def receive_webhook(
    req: Request, background_tasks: BackgroundTasks
) -> dict[str, str]:
    """Receive incoming WhatsApp events and process messages asynchronously."""
    settings = get_settings()
    raw_body = await req.body()

    if not verify_webhook_signature(
        raw_body,
        req.headers.get("X-Hub-Signature-256"),
        settings.whatsapp_app_secret,
    ):
        raise HTTPException(status_code=403, detail="Invalid webhook signature")

    payload = await req.json()
    messages = parse_whatsapp_webhook(payload)
    if not messages:
        return {"status": "ignored"}

    wa_client = WhatsAppClient(settings)
    agent = req.app.state.agent
    for msg in messages:
        background_tasks.add_task(_handle_message, agent, wa_client, msg)

    return {"status": "ok"}
