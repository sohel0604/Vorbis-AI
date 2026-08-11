from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient

from app.main import app

INITIAL_SPEC = {
    "id": "spec-test",
    "name": "Operations Portal",
    "summary": "Initial requirements.",
    "version": 1,
    "status": "draft",
    "updatedAt": "2026-08-12T00:00:00Z",
    "actors": [{"id": "admin", "name": "Admin", "permissions": ["Manage records"]}],
    "entities": [{"id": "customer", "name": "Customer", "fields": ["name"]}],
    "workflows": [{"id": "onboarding", "name": "Onboarding", "steps": ["Create"]}],
    "screens": [
        {
            "id": "overview",
            "name": "Overview",
            "purpose": "Monitor work.",
            "components": [
                {
                    "id": "metric",
                    "type": "metric",
                    "label": "Customers",
                    "description": "Active customers",
                }
            ],
        }
    ],
    "apiOperations": [
        {"id": "list", "method": "GET", "path": "/api/customers", "description": "List customers"}
    ],
    "openQuestions": [],
}


def test_project_meeting_spec_approval_workflow() -> None:
    with TestClient(app) as client:
        register = client.post(
            "/v1/auth/register",
            json={
                "email": "founder@vorbis.ai",
                "password": "a-secure-test-password",
                "fullName": "Vorbis Founder",
            },
        )
        assert register.status_code == 201
        headers = {"Authorization": f"Bearer {register.json()['accessToken']}"}

        project = client.post(
            "/v1/projects",
            headers=headers,
            json={"name": "Invoice Workspace", "summary": "Discovery in progress"},
        )
        assert project.status_code == 201
        project_id = project.json()["id"]

        meeting = client.post(
            "/v1/meetings",
            headers=headers,
            json={"projectId": project_id, "provider": "manual"},
        )
        assert meeting.status_code == 201
        meeting_id = meeting.json()["id"]

        segment = client.post(
            f"/v1/meetings/{meeting_id}/transcript",
            headers=headers,
            json={
                "speaker": "Client",
                "role": "Finance lead",
                "text": "Add invoice management, an analytics dashboard, and approval before sending invoices.",
            },
        )
        assert segment.status_code == 201
        assert segment.json()["sequence"] == 0

        generated = client.post(
            "/v1/specs/generate",
            headers=headers,
            json={
                "projectId": project_id,
                "transcript": segment.json()["text"],
                "currentSpec": INITIAL_SPEC,
            },
        )
        assert generated.status_code == 200
        assert generated.json()["provider"] == "local"
        assert generated.json()["persisted"] is True
        assert any(entity["name"] == "Invoice" for entity in generated.json()["spec"]["entities"])
        assert "Request approval" in generated.json()["spec"]["workflows"][0]["steps"]

        versions = client.get(f"/v1/specs/projects/{project_id}", headers=headers)
        assert versions.status_code == 200
        assert len(versions.json()) == 1

        approved = client.post(f"/v1/specs/{versions.json()[0]['id']}/approve", headers=headers)
        assert approved.status_code == 200
        assert approved.json()["status"] == "approved"

        bundle = client.get(f"/v1/exports/projects/{project_id}/bundle", headers=headers)
        assert bundle.status_code == 200
        with ZipFile(BytesIO(bundle.content)) as archive:
            names = archive.namelist()
            assert "product-spec.json" in names
            assert "openapi.json" in names
            assert "frontend/src/app/page.tsx" in names
            assert "frontend/src/lib/api-client.ts" in names

        ended = client.post(f"/v1/meetings/{meeting_id}/end", headers=headers)
        assert ended.status_code == 200
        assert ended.json()["status"] == "ended"


def test_anonymous_generation_cannot_persist() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/v1/specs/generate",
            json={
                "projectId": "not-owned",
                "transcript": "Build a customer dashboard with reports and approvals.",
                "currentSpec": INITIAL_SPEC,
            },
        )

    assert response.status_code == 401
