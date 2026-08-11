from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_session
from app.integrations.base import IntegrationNotConfigured
from app.integrations.figma import plugin_sync_payload
from app.integrations.github import GitHubAppClient
from app.integrations.vercel import VercelClient
from app.models import Project, SpecVersion, User
from app.schemas import (
    GitHubRepositoryCreate,
    IntegrationStatus,
    VercelDeploymentCreate,
    VercelProjectCreate,
)
from app.security import current_user

router = APIRouter(prefix="/integrations", tags=["integrations"])


def status_items() -> list[IntegrationStatus]:
    settings = get_settings()
    definitions = [
        (
            "openai",
            "AI requirement extraction and structured Product Specs",
            "https://platform.openai.com/api-keys",
            {"OPENAI_API_KEY": settings.openai_api_key},
        ),
        (
            "recall",
            "Zoom, Meet, and Teams meeting bots and transcripts",
            "https://www.recall.ai/",
            {
                "RECALL_AI_API_KEY": settings.recall_ai_api_key,
                "RECALL_AI_WEBHOOK_SECRET": settings.recall_ai_webhook_secret,
            },
        ),
        (
            "figma",
            "Figma OAuth, file inspection, and plugin synchronization",
            "https://www.figma.com/developers/apps",
            {
                "FIGMA_CLIENT_ID": settings.figma_client_id,
                "FIGMA_CLIENT_SECRET": settings.figma_client_secret,
            },
        ),
        (
            "github",
            "Customer-owned repositories through a GitHub App",
            "https://github.com/settings/apps/new",
            {
                "GITHUB_APP_ID": settings.github_app_id,
                "GITHUB_INSTALLATION_ID": settings.github_installation_id,
                "GITHUB_APP_PRIVATE_KEY": settings.github_app_private_key,
            },
        ),
        (
            "vercel",
            "Preview and production deployments",
            "https://vercel.com/account/tokens",
            {"VERCEL_ACCESS_TOKEN": settings.vercel_access_token},
        ),
        (
            "s3",
            "Generated archives, screenshots, and meeting artifacts",
            "https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html",
            {
                "S3_BUCKET": settings.s3_bucket,
                "S3_ACCESS_KEY_ID": settings.s3_access_key_id,
                "S3_SECRET_ACCESS_KEY": settings.s3_secret_access_key,
            },
        ),
    ]
    return [
        IntegrationStatus(
            provider=provider,
            configured=all(values.values()),
            purpose=purpose,
            docs_url=docs_url,
            missing=[name for name, value in values.items() if not value],
        )
        for provider, purpose, docs_url, values in definitions
    ]


@router.get("/status", response_model=list[IntegrationStatus])
async def integration_status(_: User = Depends(current_user)) -> list[IntegrationStatus]:
    return status_items()


@router.get("/figma/plugin-sync/{project_id}")
async def figma_plugin_sync(
    project_id: str,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    item = await session.scalar(
        select(SpecVersion)
        .join(Project)
        .where(Project.id == project_id, Project.owner_id == user.id)
        .order_by(SpecVersion.version.desc())
    )
    if item is None:
        raise HTTPException(status_code=404, detail="No specification exists for this project.")
    return plugin_sync_payload(item.spec)


@router.post("/github/repositories")
async def create_github_repository(
    payload: GitHubRepositoryCreate,
    _: User = Depends(current_user),
) -> dict:
    try:
        return await GitHubAppClient(get_settings()).create_repository(
            payload.name,
            payload.description,
            payload.private,
            payload.owner,
        )
    except IntegrationNotConfigured as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/vercel/projects")
async def create_vercel_project(
    payload: VercelProjectCreate,
    _: User = Depends(current_user),
) -> dict:
    try:
        return await VercelClient(get_settings()).create_project(
            payload.name,
            payload.repository,
            payload.root_directory,
        )
    except IntegrationNotConfigured as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/vercel/deployments")
async def create_vercel_deployment(
    payload: VercelDeploymentCreate,
    _: User = Depends(current_user),
) -> dict:
    try:
        return await VercelClient(get_settings()).create_deployment(
            payload.name,
            payload.project,
            payload.repository_owner,
            payload.repository_name,
            payload.ref,
            payload.production,
        )
    except IntegrationNotConfigured as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
