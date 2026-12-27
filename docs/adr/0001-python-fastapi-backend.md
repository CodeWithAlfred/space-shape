# ADR 0001: Python and FastAPI for the backend API

Status: proposed. Date: 2026-12-26.

## Context

Space Shape is becoming a global, social property marketplace with web and native mobile apps. Mobile apps cannot rely on web-only server functions, and the platform will need ingestion pipelines, area-data processing and AI features. The prototype keeps all rules in the browser and in database policies, which an audit showed is too loose for writes.

## Decision

- Build one versioned REST API (`/api/v1`) in Python with FastAPI, SQLAlchemy 2 (async), Pydantic and Alembic, on PostgreSQL with PostGIS.
- Keep the TanStack Start web app. It and the future React Native apps call this API.
- Authorization is enforced in the API: owner, organization and role are derived from the verified token and the database, never from the request body.
- Alembic is the single source of truth for this database's schema.
- During Phase 0 the API uses its own database. The prototype's Supabase database stays untouched until a data migration plan exists, so there is no moment when two tools migrate the same database.
- Tokens are verified with a configured secret or key, so the existing auth provider can keep issuing them.

## Consequences

- One contract for every client, generated from OpenAPI.
- A second language in the repository (Python beside TypeScript) and generated types to keep clients in sync.
- Workers for ingestion, media and AI can share the same models and services.
- Row-level security remains a possible second layer, but it is no longer the primary rule engine.

## Alternatives considered

- Keep all logic in TanStack server functions and Supabase policies: simplest, but it does not give native apps a stable contract and keeps rules split across layers.
- A TypeScript API service: one language everywhere, but weaker fit for the data and AI workloads planned in later phases.
