import re
from datetime import UTC, datetime

from openai import AsyncOpenAI

from app.config import Settings
from app.schemas import ApiOperation, Component, Entity, ProductSpec, Screen, Workflow

ENTITY_CANDIDATES = [
    ("customer", "Customer", ["name", "email", "company", "status"]),
    ("project", "Project", ["name", "owner", "status", "dueDate"]),
    ("invoice", "Invoice", ["number", "customer", "amount", "dueDate", "status"]),
    ("employee", "Employee", ["name", "email", "department", "role"]),
    ("appointment", "Appointment", ["customer", "service", "startTime", "status"]),
    ("inventory", "Inventory Item", ["name", "sku", "quantity", "price"]),
]


def slug(value: str) -> str:
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", value.lower()))


def article(value: str) -> str:
    return "an" if value[0].lower() in "aeiou" else "a"


class LocalSpecGenerator:
    provider = "local"

    async def generate(self, transcript: str, current: ProductSpec) -> ProductSpec:
        source = transcript.lower()
        detected = [
            Entity(id=f"entity-{slug(name)}", name=name, fields=fields)
            for keyword, name, fields in ENTITY_CANDIDATES
            if keyword in source
        ]
        entities = detected or current.entities
        approval = any(word in source for word in ("approv", "review", "confirm"))
        reporting = any(word in source for word in ("report", "analytic", "dashboard", "metric"))
        form = any(word in source for word in ("form", "create", "add", "submit", "register"))
        components = [
            Component(
                id="metric-primary",
                type="metric",
                label=f"Active {entities[0].name}s",
                description="Current records requiring attention",
            ),
            Component(
                id="table-primary",
                type="table",
                label=f"{entities[0].name} directory",
                description="Search, filter, and manage records",
            ),
        ]
        if reporting:
            components.insert(
                1,
                Component(
                    id="chart-progress",
                    type="chart",
                    label="Progress over time",
                    description="Operational trend for the last six months",
                ),
            )
        if form:
            components.append(
                Component(
                    id="form-primary",
                    type="form",
                    label=f"Add {entities[0].name}",
                    description="Capture a new record",
                )
            )
        screens = [
            Screen(
                id="screen-overview",
                name="Overview",
                purpose="Monitor operations and take action quickly.",
                components=components,
            )
        ]
        screens.extend(
            Screen(
                id=f"screen-{slug(entity.name)}",
                name=f"{entity.name}s",
                purpose=f"Manage {entity.name.lower()} records.",
                components=[
                    Component(
                        id=f"table-{slug(entity.name)}",
                        type="table",
                        label=f"{entity.name} list",
                        description=f"All {entity.name.lower()} records",
                    )
                ],
            )
            for entity in entities
        )
        operations: list[ApiOperation] = []
        for entity in entities:
            path = f"/api/{slug(entity.name)}s"
            operations.extend(
                [
                    ApiOperation(
                        id=f"api-{slug(entity.name)}-list",
                        method="GET",
                        path=path,
                        description=f"List {entity.name.lower()} records",
                    ),
                    ApiOperation(
                        id=f"api-{slug(entity.name)}-create",
                        method="POST",
                        path=path,
                        description=f"Create {article(entity.name)} {entity.name.lower()} record",
                    ),
                ]
            )
        return current.model_copy(
            update={
                "version": current.version + 1,
                "status": "draft",
                "updated_at": datetime.now(UTC).isoformat(),
                "summary": f"A responsive operations workspace centered on {', '.join(entity.name.lower() for entity in entities)}.",
                "entities": entities,
                "workflows": [
                    Workflow(
                        id="workflow-primary",
                        name=f"{entities[0].name} lifecycle",
                        steps=[
                            "Create record",
                            "Assign owner",
                            "Request approval" if approval else "Track progress",
                            "Complete and archive",
                        ],
                    )
                ],
                "screens": screens,
                "api_operations": operations,
                "open_questions": [
                    "Who can create and edit records?",
                    "What happens when an approval is rejected?"
                    if approval
                    else "Does this workflow require an approval step?",
                    "Which notifications should be sent automatically?",
                ],
            }
        )


class OpenAISpecGenerator:
    provider = "openai"

    def __init__(self, settings: Settings) -> None:
        self.model = settings.openai_model
        self.client = AsyncOpenAI(
            api_key=settings.openai_api_key, base_url=settings.openai_base_url
        )

    async def generate(self, transcript: str, current: ProductSpec) -> ProductSpec:
        response = await self.client.responses.parse(
            model=self.model,
            input=[
                {
                    "role": "system",
                    "content": "You are the product architect for Vorbis AI. Convert the meeting transcript into the supplied ProductSpec schema. Preserve stable IDs when concepts remain, increment the version once, mark it draft, identify contradictions as open questions, and never invent credentials or claim external integrations exist.",
                },
                {
                    "role": "user",
                    "content": f"Current spec:\n{current.model_dump_json(by_alias=True)}\n\nMeeting transcript:\n{transcript}",
                },
            ],
            text_format=ProductSpec,
        )
        if response.output_parsed is None:
            raise RuntimeError("OpenAI returned no structured product specification.")
        return response.output_parsed.model_copy(
            update={
                "version": current.version + 1,
                "status": "draft",
                "updated_at": datetime.now(UTC).isoformat(),
            }
        )


class SpecGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.local = LocalSpecGenerator()

    async def generate(self, transcript: str, current: ProductSpec) -> tuple[ProductSpec, str]:
        if self.settings.ai_provider == "openai" and self.settings.openai_api_key:
            try:
                result = await OpenAISpecGenerator(self.settings).generate(transcript, current)
                return result, "openai"
            except Exception:
                if not self.settings.ai_fallback_enabled:
                    raise
        return await self.local.generate(transcript, current), "local"
