from typing import Any

from app.config import Settings
from app.integrations.base import HttpIntegration, IntegrationNotConfigured


class VercelClient(HttpIntegration):
    def __init__(self, settings: Settings) -> None:
        if not settings.vercel_access_token:
            raise IntegrationNotConfigured("VERCEL_ACCESS_TOKEN is not configured.")
        super().__init__(
            "https://api.vercel.com",
            {"Authorization": f"Bearer {settings.vercel_access_token}"},
        )
        self.team_id = settings.vercel_team_id

    @property
    def team_params(self) -> dict[str, str]:
        return {"teamId": self.team_id} if self.team_id else {}

    async def create_project(
        self,
        name: str,
        repository: str,
        root_directory: str | None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": name,
            "framework": "nextjs",
            "gitRepository": {"type": "github", "repo": repository},
        }
        if root_directory:
            payload["rootDirectory"] = root_directory
        return await self.request(
            "POST",
            "/v11/projects",
            params=self.team_params,
            json=payload,
        )

    async def create_deployment(
        self,
        name: str,
        project: str,
        repository_owner: str,
        repository_name: str,
        ref: str,
        production: bool,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": name,
            "project": project,
            "gitSource": {
                "type": "github",
                "org": repository_owner,
                "repo": repository_name,
                "ref": ref,
            },
        }
        if production:
            payload["target"] = "production"
        return await self.request(
            "POST",
            "/v13/deployments",
            params=self.team_params,
            json=payload,
        )
