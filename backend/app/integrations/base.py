from typing import Any

import httpx


class IntegrationNotConfigured(RuntimeError):
    pass


class HttpIntegration:
    def __init__(self, base_url: str, headers: dict[str, str]) -> None:
        self.base_url = base_url.rstrip("/")
        self.headers = headers

    async def request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        async with httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30,
        ) as client:
            response = await client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}
