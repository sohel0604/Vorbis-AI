import { z } from "zod";

const componentSchema = z.object({
  id: z.string(),
  type: z.enum(["metric", "table", "form", "list", "chart"]),
  label: z.string(),
  description: z.string(),
});

export const productSpecSchema = z.object({
  id: z.string(),
  name: z.string(),
  summary: z.string(),
  version: z.number().int().positive(),
  status: z.enum(["draft", "approved"]),
  updatedAt: z.string(),
  actors: z.array(z.object({
    id: z.string(),
    name: z.string(),
    permissions: z.array(z.string()),
  })),
  entities: z.array(z.object({
    id: z.string(),
    name: z.string(),
    fields: z.array(z.string()),
  })),
  workflows: z.array(z.object({
    id: z.string(),
    name: z.string(),
    steps: z.array(z.string()),
  })),
  screens: z.array(z.object({
    id: z.string(),
    name: z.string(),
    purpose: z.string(),
    components: z.array(componentSchema),
  })),
  apiOperations: z.array(z.object({
    id: z.string(),
    method: z.enum(["GET", "POST", "PATCH", "DELETE"]),
    path: z.string(),
    description: z.string(),
  })),
  openQuestions: z.array(z.string()),
});

export type ProductSpec = z.infer<typeof productSpecSchema>;

export const initialProductSpec: ProductSpec = {
  id: "spec-aurora",
  name: "Client Operations Portal",
  summary: "A shared workspace for managing customers, projects, and delivery progress.",
  version: 1,
  status: "draft",
  updatedAt: new Date().toISOString(),
  actors: [
    { id: "actor-admin", name: "Admin", permissions: ["Manage customers", "Manage projects", "View reports"] },
    { id: "actor-client", name: "Client", permissions: ["View projects", "Comment on milestones"] },
  ],
  entities: [
    { id: "entity-customer", name: "Customer", fields: ["name", "email", "company", "status"] },
    { id: "entity-project", name: "Project", fields: ["name", "owner", "progress", "dueDate"] },
  ],
  workflows: [
    { id: "workflow-onboarding", name: "Customer onboarding", steps: ["Create customer", "Assign project", "Invite client", "Track delivery"] },
  ],
  screens: [
    {
      id: "screen-overview",
      name: "Overview",
      purpose: "Give the team an immediate view of delivery health.",
      components: [
        { id: "metric-active", type: "metric", label: "Active projects", description: "Projects currently in delivery" },
        { id: "metric-review", type: "metric", label: "Awaiting review", description: "Items requiring client feedback" },
        { id: "table-projects", type: "table", label: "Recent projects", description: "Latest projects and their progress" },
      ],
    },
    {
      id: "screen-customers",
      name: "Customers",
      purpose: "Manage customer records and onboarding.",
      components: [
        { id: "list-customers", type: "list", label: "Customer directory", description: "Searchable customer list" },
        { id: "form-customer", type: "form", label: "Add customer", description: "Create a new customer record" },
      ],
    },
  ],
  apiOperations: [
    { id: "api-projects-list", method: "GET", path: "/api/projects", description: "List projects" },
    { id: "api-customers-create", method: "POST", path: "/api/customers", description: "Create a customer" },
    { id: "api-project-update", method: "PATCH", path: "/api/projects/{id}", description: "Update project progress" },
  ],
  openQuestions: ["Which roles can approve a completed milestone?", "Should clients receive email notifications?"],
};