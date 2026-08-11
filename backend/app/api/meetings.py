from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_session
from app.integrations.base import IntegrationNotConfigured
from app.integrations.recall import RecallClient
from app.models import Meeting, Project, TranscriptSegment, User
from app.schemas import MeetingCreate, MeetingRead, TranscriptCreate, TranscriptRead
from app.security import current_user

router = APIRouter(prefix="/meetings", tags=["meetings"])


async def owned_project(project_id: str, user_id: str, session: AsyncSession) -> Project:
    project = await session.scalar(
        select(Project).where(Project.id == project_id, Project.owner_id == user_id)
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


async def owned_meeting(meeting_id: str, user_id: str, session: AsyncSession) -> Meeting:
    meeting = await session.scalar(
        select(Meeting).join(Project).where(Meeting.id == meeting_id, Project.owner_id == user_id)
    )
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    return meeting


@router.post("", response_model=MeetingRead, status_code=status.HTTP_201_CREATED)
async def create_meeting(
    payload: MeetingCreate,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Meeting:
    await owned_project(payload.project_id, user.id, session)
    meeting = Meeting(
        project_id=payload.project_id, provider=payload.provider, join_url=payload.join_url
    )
    session.add(meeting)
    await session.flush()
    if payload.provider == "recall":
        if not payload.join_url:
            raise HTTPException(
                status_code=400, detail="joinUrl is required for a Recall meeting bot."
            )
        try:
            bot = await RecallClient(get_settings()).create_bot(
                payload.join_url,
                meeting.id,
                payload.project_id,
            )
        except IntegrationNotConfigured as error:
            raise HTTPException(status_code=503, detail=str(error)) from error
        meeting.external_id = str(bot["id"])
    await session.commit()
    await session.refresh(meeting)
    return meeting


@router.post(
    "/{meeting_id}/transcript", response_model=TranscriptRead, status_code=status.HTTP_201_CREATED
)
async def append_transcript(
    meeting_id: str,
    payload: TranscriptCreate,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> TranscriptSegment:
    meeting = await owned_meeting(meeting_id, user.id, session)
    if meeting.status != "active":
        raise HTTPException(status_code=409, detail="The meeting has ended.")
    sequence = payload.sequence
    if sequence is None:
        sequence = int(
            await session.scalar(
                select(func.count())
                .select_from(TranscriptSegment)
                .where(TranscriptSegment.meeting_id == meeting_id)
            )
            or 0
        )
    segment = TranscriptSegment(
        meeting_id=meeting_id,
        speaker=payload.speaker,
        role=payload.role,
        text=payload.text,
        sequence=sequence,
        spoken_at=payload.spoken_at or datetime.now(UTC),
    )
    session.add(segment)
    await session.commit()
    await session.refresh(segment)
    return segment


@router.get("/{meeting_id}/transcript", response_model=list[TranscriptRead])
async def list_transcript(
    meeting_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> list[TranscriptSegment]:
    await owned_meeting(meeting_id, user.id, session)
    result = await session.scalars(
        select(TranscriptSegment)
        .where(TranscriptSegment.meeting_id == meeting_id)
        .order_by(TranscriptSegment.sequence)
    )
    return list(result)


@router.post("/{meeting_id}/end", response_model=MeetingRead)
async def end_meeting(
    meeting_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> Meeting:
    meeting = await owned_meeting(meeting_id, user.id, session)
    meeting.status = "ended"
    meeting.ended_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(meeting)
    return meeting
