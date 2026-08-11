from typing import Any
from urllib.parse import urlencode

from app.config import Settings
from app.integrations.base import HttpIntegration, IntegrationNotConfigured


class RecallClient(HttpIntegration):
    def __init__(self, settings: Settings) -> None:
        if not settings.recall_ai_api_key:
            raise IntegrationNotConfigured("RECALL_AI_API_KEY is not configured.")
        super().__init__(
            settings.recall_ai_base_url,
            {"Authorization": f"Token {settings.recall_ai_api_key}"},
        )
        self.settings = settings

    async def create_bot(
        self,
        meeting_url: str,
        meeting_id: str,
        project_id: str,
        join_at: str | None = None,
    ) -> dict[str, Any]:
        query = urlencode({"token": self.settings.recall_ai_webhook_secret or ""})
        callback = (
            f"{self.settings.backend_public_url.rstrip('/')}/v1/webhooks/recall/realtime?{query}"
        )
        payload: dict[str, Any] = {
            "meeting_url": meeting_url,
            "bot_name": "Vorbis AI",
            "metadata": {"meeting_id": meeting_id, "project_id": project_id},
            "recording_config": {
                "transcript": {
                    "provider": {
                        "recallai_streaming": {
                            "language_code": "en",
                            "mode": "prioritize_low_latency",
                        }
                    }
                },
                "realtime_endpoints": [
                    {
                        "type": "webhook",
                        "url": callback,
                        "events": [
                            "transcript.data",
                            "participant_events.join",
                            "participant_events.leave",
                        ],
                    }
                ],
                "retention": {"type": "timed", "hours": 168},
            },
        }
        if join_at:
            payload["join_at"] = join_at
        return await self.request("POST", "/api/v1/bot/", json=payload)

    async def leave_bot(self, bot_id: str) -> dict[str, Any]:
        return await self.request("POST", f"/api/v1/bot/{bot_id}/leave_call/")
