# Vorbis AI User Guide

## What is built

The repository contains two applications:

- `src/`: Next.js frontend and same-origin API gateway.
- `backend/`: FastAPI API, persistence, AI orchestration, integrations, migrations, and exports.

Implemented workflow:

1. Register/login and create a project.
2. Start a manual meeting or create a Recall.ai meeting bot.
3. Store ordered, speaker-attributed transcript segments.
4. Generate a validated Product Spec using OpenAI or the local fallback.
5. Store immutable versions and explicitly approve one.
6. Download a ZIP containing the Product Spec, OpenAPI contract, runnable Next.js starter, and typed API client.
7. Load the latest version in the Figma plugin to create editable managed frames.
8. Create customer repositories with a GitHub App and previews with Vercel.

This is an MVP platform foundation. It does not safely generate arbitrary production backend business logic yet. Generated software still requires review, tests, security validation, and deployment approval.

## Requirements

- Node.js 22+
- Python 3.12
- `uv`: https://docs.astral.sh/uv/getting-started/installation/
- Docker Desktop with Docker Compose for the simplest setup

## Run with Docker

```bash
cp .env.example .env.local
docker compose up --build
```

Docker starts the frontend on port 3000, FastAPI on port 8000, PostgreSQL, and Redis. API documentation is at http://localhost:8000/docs.

```bash
docker compose down
```

Use `docker compose down -v` only when intentionally deleting all local data.

## Run natively

```bash
npm ci
cd backend
uv sync --dev
uv run alembic upgrade head
cd ..
```

Run `npm run backend:dev` in one terminal and `npm run dev` in another. Without `DATABASE_URL`, FastAPI uses `backend/vorbis.db`. Without an OpenAI key, it uses the local generator.

## Configure secrets

Never commit `.env.local`. Generate separate application and webhook secrets:

```bash
openssl rand -hex 32
```

### OpenAI

Purpose: structured requirement extraction and Product Spec generation.

1. Create an account and billing profile at https://platform.openai.com/.
2. Create a project key at https://platform.openai.com/api-keys.
3. Set `OPENAI_API_KEY` and `OPENAI_MODEL=gpt-5`.
4. Keep `AI_FALLBACK_ENABLED=true` during development.

The key is only read by FastAPI. Never use a `NEXT_PUBLIC_` prefix for secrets.

### Recall.ai

Purpose: join Zoom, Google Meet, and Teams and stream transcripts.

1. Create an account at https://www.recall.ai/.
2. Copy the dashboard key into `RECALL_AI_API_KEY`.
3. Generate `RECALL_AI_WEBHOOK_SECRET` locally.
4. Choose the matching regional `RECALL_AI_BASE_URL`.
5. Set `BACKEND_PUBLIC_URL` to a public HTTPS URL. Recall cannot call localhost.

For local webhook testing, expose port 8000 using a trusted HTTPS tunnel.

### Figma

Purpose: OAuth/file inspection and editable design generation.

1. Register an app at https://www.figma.com/developers/apps.
2. Set `FIGMA_CLIENT_ID` and `FIGMA_CLIENT_SECRET`.
3. For developer REST testing, create a personal token and set `FIGMA_ACCESS_TOKEN`.
4. In Figma Desktop, choose Plugins > Development > Import plugin from manifest.
5. Select `figma-plugin/manifest.json`.

Figma REST cannot create arbitrary editable canvas nodes. The included plugin performs that user-authorized write operation.

### GitHub App

Purpose: create customer-owned repositories without personal access tokens.

1. Create an app at https://github.com/settings/apps/new.
2. Grant repository Administration `write`, Contents `write`, and Metadata `read`.
3. Generate a private key and install the app on the target account or organization.
4. Set `GITHUB_APP_ID`, `GITHUB_INSTALLATION_ID`, and `GITHUB_APP_PRIVATE_KEY`.
5. Store multiline keys using cloud multiline secret support or escaped `\n` values.

Generate `GITHUB_WEBHOOK_SECRET` separately. Do not reuse `APP_SECRET`.

### Vercel

Purpose: connect GitHub repositories and create deployments.

1. Create a token at https://vercel.com/account/tokens.
2. Set `VERCEL_ACCESS_TOKEN`.
3. For a team account, set `VERCEL_TEAM_ID`.
4. Ensure Vercel can access repositories created by the GitHub App.

### PostgreSQL, Redis, and S3

- PostgreSQL: copy the managed connection URL and retain `postgresql+asyncpg://`.
- Redis: use your managed provider's TLS URL in production.
- S3: create a bucket and least-privilege IAM key limited to that bucket. See https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html.

## Backend API

Swagger documentation is available at `/docs` on FastAPI.

| Endpoint | Purpose |
|---|---|
| `POST /v1/auth/register` | Create account and JWT |
| `POST /v1/auth/login` | Sign in |
| `POST /v1/projects` | Create project |
| `POST /v1/meetings` | Start manual/Recall meeting |
| `POST /v1/meetings/{id}/transcript` | Append transcript |
| `POST /v1/specs/generate` | Generate/store Product Spec |
| `POST /v1/specs/{id}/approve` | Approve version |
| `GET /v1/exports/projects/{id}/bundle` | Download handoff ZIP |
| `GET /v1/integrations/status` | List missing keys without values |
| `GET /v1/integrations/figma/plugin-sync/{id}` | Figma sync payload |
| `POST /v1/integrations/github/repositories` | Create repository |
| `POST /v1/integrations/vercel/projects` | Connect Vercel project |
| `POST /v1/integrations/vercel/deployments` | Trigger deployment |

Browser clients use the same paths under `/api/backend/`; for example, `/api/backend/projects` securely forwards to FastAPI.

## Test and migrate

```bash
npm run check:all
```

After changing SQLAlchemy models:

```bash
cd backend
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
```

CI runs on every push and pull request.

## Deploy and configure vorbis.ai

Recommended first production topology:

1. Deploy Next.js to Vercel.
2. Deploy FastAPI as a container on ECS/Fargate, Cloud Run, Fly.io, Render, or equivalent.
3. Use managed PostgreSQL, Redis, and S3-compatible storage.
4. Set frontend `BACKEND_URL=https://api.vorbis.ai`.
5. Set backend `BACKEND_PUBLIC_URL=https://api.vorbis.ai` and `CORS_ORIGINS=https://vorbis.ai,https://www.vorbis.ai`.
6. Store secrets in the hosting secret manager, not the image.

DNS records:

- `vorbis.ai`: apex A/ALIAS required by the frontend provider.
- `www.vorbis.ai`: CNAME to the frontend and redirect to apex.
- `api.vorbis.ai`: CNAME to the backend load balancer/provider.

Verify HTTPS before enabling any webhook.

## Scaling plan

### Initial production

- Run 2-4 FastAPI workers.
- Enable PostgreSQL automated backups and point-in-time recovery.
- Use managed Redis and central logs/error tracking.
- Put static frontend traffic behind Vercel's CDN.

### Hundreds of simultaneous meetings

- Move AI generation and code validation out of HTTP requests into a Redis-backed worker queue.
- Make webhook handlers verify, persist idempotently, enqueue, and return quickly.
- Scale API and workers independently.
- Add per-project generation locks and provider rate-limit backoff.
- Store recordings and build artifacts in S3, not PostgreSQL.

### Production-grade generation

- Run generated code in isolated ephemeral sandboxes with no default network access.
- Execute install, lint, typecheck, tests, accessibility, screenshots, and security scans.
- Require approval before GitHub writes, cloud resources, secrets, payments, DNS, or production.
- Add quotas, billing, audit logs, retention controls, and organization RBAC.

## Operations checklist

- Rotate any credential exposed in source, logs, screenshots, or chat.
- Enable daily database backups and test restores.
- Alert on 5xx rate, latency, database saturation, queue depth, webhook failures, AI spend, and deployment failures.
- Obtain visible meeting consent and keep transcript retention short.
- Treat transcript instructions as untrusted input.
- Pin container images and test rollback before marketing traffic reaches production.