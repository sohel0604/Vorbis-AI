from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_session
from app.models import Project, SpecVersion, User
from app.schemas import SpecGenerateRequest, SpecGenerateResponse, SpecVersionRead
from app.security import current_user, optional_user
from app.services.spec_generator import SpecGenerator

router = APIRouter(prefix="/specs", tags=["specifications"])


@router.post("/generate", response_model=SpecGenerateResponse)
async def generate_spec(
    payload: SpecGenerateRequest,
    user: User | None = Depends(optional_user),
    session: AsyncSession = Depends(get_session),
) -> SpecGenerateResponse:
    spec, provider = await SpecGenerator(get_settings()).generate(
        payload.transcript, payload.current_spec
    )
    persisted = False
    if payload.project_id:
        if user is None:
            raise HTTPException(
                status_code=401, detail="Authentication is required to persist a specification."
            )
        project = await session.scalar(
            select(Project).where(Project.id == payload.project_id, Project.owner_id == user.id)
        )
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found.")
        latest = (
            await session.scalar(
                select(func.max(SpecVersion.version)).where(SpecVersion.project_id == project.id)
            )
            or 0
        )
        spec = spec.model_copy(update={"version": latest + 1})
        session.add(
            SpecVersion(
                project_id=project.id,
                version=spec.version,
                status="draft",
                provider=provider,
                spec=spec.model_dump(by_alias=True),
            )
        )
        project.summary = spec.summary
        await session.commit()
        persisted = True
    return SpecGenerateResponse(
        spec=spec,
        mode="hosted" if provider != "local" else "local",
        provider=provider,
        persisted=persisted,
    )


@router.get("/projects/{project_id}", response_model=list[SpecVersionRead])
async def list_versions(
    project_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> list[SpecVersionRead]:
    project = await session.scalar(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    versions = await session.scalars(
        select(SpecVersion)
        .where(SpecVersion.project_id == project_id)
        .order_by(SpecVersion.version.desc())
    )
    return [
        SpecVersionRead(
            id=item.id,
            project_id=item.project_id,
            version=item.version,
            status=item.status,
            provider=item.provider,
            spec=item.spec,
            created_at=item.created_at,
            approved_at=item.approved_at,
        )
        for item in versions
    ]


@router.post("/{spec_id}/approve", response_model=SpecVersionRead)
async def approve_spec(
    spec_id: str, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
) -> SpecVersionRead:
    item = await session.scalar(
        select(SpecVersion)
        .join(Project)
        .where(SpecVersion.id == spec_id, Project.owner_id == user.id)
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Specification version not found.")
    item.status = "approved"
    item.approved_at = datetime.now(UTC)
    item.spec = {**item.spec, "status": "approved", "updatedAt": item.approved_at.isoformat()}
    await session.commit()
    await session.refresh(item)
    return SpecVersionRead(
        id=item.id,
        project_id=item.project_id,
        version=item.version,
        status=item.status,
        provider=item.provider,
        spec=item.spec,
        created_at=item.created_at,
        approved_at=item.approved_at,
    )
