import re

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Project, SpecVersion, User
from app.security import current_user
from app.services.artifacts import project_bundle

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/projects/{project_id}/bundle")
async def export_project_bundle(
    project_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    result = await session.execute(
        select(Project, SpecVersion)
        .join(SpecVersion)
        .where(Project.id == project_id, Project.owner_id == user.id)
        .order_by(SpecVersion.version.desc())
        .limit(1)
    )
    row = result.first()
    if row is None:
        raise HTTPException(status_code=404, detail="No specification exists for this project.")
    project, version = row
    filename = re.sub(r"[^a-z0-9]+", "-", project.name.lower()).strip("-")
    return StreamingResponse(
        project_bundle(version.spec),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}-v{version.version}.zip"'
        },
    )
