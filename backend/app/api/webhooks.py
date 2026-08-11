import hashlib
import secrets
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_session
from app.models import IntegrationEvent, Meeting, TranscriptSegment

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def nested(payload: dict[str, Any], *path: str) -> Any:
    value: Any = payload
    for key in path:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def transcript_values(payload: dict[str, Any]) -> tuple[str | None, str, str]:
    words = nested(payload, "data", "data", "words") or nested(payload, "data", "words") or []
    text = " ".join(
        str(word.get("text", "")).strip() for word in words if isinstance(word, dict)
    ).strip()
    participant = (
        nested(payload, "data", "data", "participant")
        or nested(payload, "data", "participant")
        or {}
    )
    speaker = participant.get("name") if isinstance(participant, dict) else None
    bot_id = nested(payload, "data", "bot", "id") or nested(payload, "bot", "id")
    return str(bot_id) if bot_id else None, str(speaker or "Participant"), text


@router.post("/recall/realtime")
async def recall_realtime(
    request: Request,
    token: str = Query(default=""),
    event_header: str | None = Header(default=None, alias="X-Recall-Event-Id"),
    session: AsyncSession = Depends(get_session),
) -> dict[str, bool]:
    secret = get_settings().recall_ai_webhook_secret
    if not secret or not secrets.compare_digest(token, secret):
        raise HTTPException(status_code=401, detail="Invalid Recall webhook token.")
    body = await request.body()
    payload = await request.json()
    event_type = str(payload.get("event", "unknown"))
    event_id = event_header or hashlib.sha256(body).hexdigest()
    existing = await session.scalar(
        select(IntegrationEvent).where(
            IntegrationEvent.provider == "recall",
            IntegrationEvent.event_id == event_id,
        )
    )
    if existing:
        return {"accepted": True}
    event = IntegrationEvent(
        provider="recall",
        event_id=event_id,
        event_type=event_type,
        payload=payload,
    )
    session.add(event)
    try:
        if event_type == "transcript.data":
            bot_id, speaker, text = transcript_values(payload)
            if bot_id and text:
                meeting = await session.scalar(select(Meeting).where(Meeting.external_id == bot_id))
                if meeting:
                    sequence = int(
                        await session.scalar(
                            select(func.count())
                            .select_from(TranscriptSegment)
                            .where(TranscriptSegment.meeting_id == meeting.id)
                        )
                        or 0
                    )
                    session.add(
                        TranscriptSegment(
                            meeting_id=meeting.id,
                            sequence=sequence,
                            speaker=speaker,
                            role="Participant",
                            text=text,
                        )
                    )
        event.processed = True
    except Exception as error:
        event.error = str(error)
    await session.commit()
    return {"accepted": True}
