from typing import Any

from app.config import Settings
from app.integrations.base import HttpIntegration, IntegrationNotConfigured


class FigmaClient(HttpIntegration):
    def __init__(self, settings: Settings) -> None:
        if not settings.figma_access_token:
            raise IntegrationNotConfigured("FIGMA_ACCESS_TOKEN is not configured.")
        super().__init__(
            "https://api.figma.com",
            {"Authorization": f"Bearer {settings.figma_access_token}"},
        )

    async def get_file(self, file_key: str) -> dict[str, Any]:
        return await self.request("GET", f"/v1/files/{file_key}")


def plugin_sync_payload(spec: dict[str, Any]) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "source": "vorbis-ai",
        "specId": spec["id"],
        "version": spec["version"],
        "screens": spec["screens"],
        "instructions": {
            "mode": "dry-run",
            "preserveUnmanagedNodes": True,
            "managedNodeIdKey": "vorbisNodeId",
        },
    }
