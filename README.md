# Vorbis AI

Vorbis AI turns product discovery conversations into a versioned Product Spec, live preview, API contract, editable Figma frames, and downloadable frontend handoff.

## Current capabilities

- Next.js meeting workspace with live requirement input
- FastAPI backend with JWT authentication and PostgreSQL/SQLite persistence
- Projects, meetings, ordered transcripts, spec versions, approvals, and ZIP exports
- OpenAI structured-output adapter with a no-key deterministic fallback
- Recall.ai meeting bot and real-time transcript webhook adapter
- Figma plugin sync and editable-frame development plugin
- GitHub App repository creation and Vercel deployment adapters
- Redis readiness, Alembic migrations, Docker images, Compose, and CI

## Quick start

```bash
cp .env.example .env.local
docker compose up --build
```

Open:

- App: http://localhost:3000
- Backend API docs: http://localhost:8000/docs
- Health: http://localhost:3000/api/health

The Product Spec generator works without external keys. Add keys to `.env.local` as integrations are enabled.

For native development, credential setup, API sources, deployment, DNS, and scaling, read [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## Validation

```bash
npm run check:all
```

This runs Python tests/lint and the frontend lint, typecheck, and production build.
