import { ProductSpec, productSpecSchema } from "@/lib/product-spec";

const entityCandidates = [
  { match: "customer", name: "Customer", fields: ["name", "email", "company", "status"] },
  { match: "project", name: "Project", fields: ["name", "owner", "status", "dueDate"] },
  { match: "invoice", name: "Invoice", fields: ["number", "customer", "amount", "dueDate", "status"] },
  { match: "employee", name: "Employee", fields: ["name", "email", "department", "role"] },
  { match: "appointment", name: "Appointment", fields: ["customer", "service", "startTime", "status"] },
  { match: "inventory", name: "Inventory Item", fields: ["name", "sku", "quantity", "price"] },
];

function toId(value: string) {
  return value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
}

function indefiniteArticle(value: string) {
  return /^[aeiou]/i.test(value) ? "an" : "a";
}

export function generateProductSpec(transcript: string, current: ProductSpec): ProductSpec {
  const source = transcript.toLowerCase();
  const detectedEntities = entityCandidates
    .filter((candidate) => source.includes(candidate.match))
    .map((candidate) => ({ id: `entity-${toId(candidate.name)}`, name: candidate.name, fields: candidate.fields }));
  const entities = detectedEntities.length > 0 ? detectedEntities : current.entities;
  const includesApproval = /approv|review|confirm/.test(source);
  const includesReporting = /report|analytic|dashboard|metric/.test(source);
  const includesForm = /form|create|add|submit|register/.test(source);

  const components: ProductSpec["screens"][number]["components"] = [
    { id: "metric-primary", type: "metric", label: `Active ${entities[0].name}s`, description: "Current records requiring attention" },
    { id: "table-primary", type: "table", label: `${entities[0].name} directory`, description: "Search, filter, and manage records" },
  ];
  if (includesReporting) components.splice(1, 0, { id: "chart-progress", type: "chart", label: "Progress over time", description: "Operational trend for the last six months" });
  if (includesForm) components.push({ id: "form-primary", type: "form", label: `Add ${entities[0].name}`, description: "Capture a new record" });

  const next: ProductSpec = {
    ...current,
    version: current.version + 1,
    status: "draft",
    updatedAt: new Date().toISOString(),
    summary: `A responsive operations workspace centered on ${entities.map((entity) => entity.name.toLowerCase()).join(", ")}.`,
    entities,
    workflows: [{
      id: "workflow-primary",
      name: `${entities[0].name} lifecycle`,
      steps: ["Create record", "Assign owner", includesApproval ? "Request approval" : "Track progress", "Complete and archive"],
    }],
    screens: [
      { id: "screen-overview", name: "Overview", purpose: "Monitor operations and take action quickly.", components },
      ...entities.map((entity) => ({
        id: `screen-${toId(entity.name)}`,
        name: `${entity.name}s`,
        purpose: `Manage ${entity.name.toLowerCase()} records.`,
        components: [{ id: `table-${toId(entity.name)}`, type: "table" as const, label: `${entity.name} list`, description: `All ${entity.name.toLowerCase()} records` }],
      })),
    ],
    apiOperations: entities.flatMap((entity) => {
      const path = `/api/${toId(entity.name)}s`;
      return [
        { id: `api-${toId(entity.name)}-list`, method: "GET" as const, path, description: `List ${entity.name.toLowerCase()} records` },
        { id: `api-${toId(entity.name)}-create`, method: "POST" as const, path, description: `Create ${indefiniteArticle(entity.name)} ${entity.name.toLowerCase()} record` },
      ];
    }),
    openQuestions: [
      "Who can create and edit records?",
      includesApproval ? "What happens when an approval is rejected?" : "Does this workflow require an approval step?",
      "Which notifications should be sent automatically?",
    ],
  };

  return productSpecSchema.parse(next);
}