import base64
import json
import os
import subprocess
import tempfile
from datetime import UTC, datetime, timedelta
from typing import Any

from app.config import Settings
from app.integrations.base import HttpIntegration, IntegrationNotConfigured


def base64_url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class GitHubAppClient:
    def __init__(self, settings: Settings) -> None:
        required = (
            settings.github_app_id,
            settings.github_installation_id,
            settings.github_app_private_key,
        )
        if not all(required):
            raise IntegrationNotConfigured(
                "GITHUB_APP_ID, GITHUB_INSTALLATION_ID, and GITHUB_APP_PRIVATE_KEY are required."
            )
        self.settings = settings

    def app_jwt(self) -> str:
        now = datetime.now(UTC)
        private_key = self.settings.github_app_private_key.replace("\\n", "\n")
        header = base64_url(
            json.dumps({"alg": "RS256", "typ": "JWT"}, separators=(",", ":")).encode()
        )
        payload = base64_url(
            json.dumps(
                {
                    "iat": int((now - timedelta(seconds=60)).timestamp()),
                    "exp": int((now + timedelta(minutes=9)).timestamp()),
                    "iss": self.settings.github_app_id,
                },
                separators=(",", ":"),
            ).encode()
        )
        signing_input = f"{header}.{payload}".encode()
        key_path = ""
        try:
            with tempfile.NamedTemporaryFile(mode="w", delete=False) as key_file:
                key_file.write(private_key)
                key_path = key_file.name
            os.chmod(key_path, 0o600)
            result = subprocess.run(
                ["openssl", "dgst", "-sha256", "-sign", key_path],
                input=signing_input,
                capture_output=True,
                check=True,
            )
        finally:
            if key_path:
                os.unlink(key_path)
        return f"{header}.{payload}.{base64_url(result.stdout)}"

    async def installation_token(self) -> str:
        client = HttpIntegration(
            "https://api.github.com",
            {
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {self.app_jwt()}",
                "X-GitHub-Api-Version": "2026-03-10",
            },
        )
        result = await client.request(
            "POST",
            f"/app/installations/{self.settings.github_installation_id}/access_tokens",
        )
        return str(result["token"])

    async def create_repository(
        self,
        name: str,
        description: str,
        private: bool,
        owner: str | None,
    ) -> dict[str, Any]:
        token = await self.installation_token()
        client = HttpIntegration(
            "https://api.github.com",
            {
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2026-03-10",
            },
        )
        path = f"/orgs/{owner}/repos" if owner else "/user/repos"
        return await client.request(
            "POST",
            path,
            json={
                "name": name,
                "description": description,
                "private": private,
                "auto_init": False,
                "has_issues": True,
                "delete_branch_on_merge": True,
            },
        )
