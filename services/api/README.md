# Space Shape API

Versioned REST API for Space Shape: reference data (markets, places), identity, listings with a moderated lifecycle, and geographic search. Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, PostgreSQL with PostGIS.

See `docs/adr/0001-python-fastapi-backend.md` for why it exists and how it fits with the web app.

## Run it

With Docker (database and API, migrations run on start):

```bash
docker compose up --build
docker compose run --rm api space-api seed-dev      # development reference data
open http://localhost:8000/docs
```

Without Docker (needs a PostgreSQL 15+ server with PostGIS):

```bash
cd services/api
python -m venv .venv && . .venv/bin/activate
cp .env.example .env
make install && make migrate && make seed && make run
```

## Everyday commands

| Command | What it does |
| --- | --- |
| `make test` | Runs the tests against a real PostGIS database (set `SPACE_TEST_DATABASE_URL` if needed) |
| `make lint` / `make format` | Ruff checks and formatting |
| `alembic revision --autogenerate -m "..."` | Creates a migration; review it before committing |
| `space-api grant-staff <user-uuid>` | Marks a user as platform staff (moderator) |
| `space-api openapi > openapi.json` | Exports the API contract for client generation |

## Layout

```
src/space_shape_api/
  config.py db.py security.py errors.py   settings, database, token verification, error format
  modules/reference/   markets, currencies, places
  modules/identity/    profiles, organizations
  modules/listings/    models, lifecycle rules, service, endpoints
  modules/search/      filters, keyset pagination, geographic search
  modules/admin/       moderation queue and decisions
migrations/            Alembic history (single source of truth for this database)
seeds/dev/             development reference data, never loaded in staging or production
tests/                 API tests against a migrated PostGIS database
```

## Rules the code enforces

- Who is calling comes from the verified token. Owner and status are never accepted from a request body, and unknown fields are rejected.
- Listings move through a fixed lifecycle (`draft`, `in_review`, `active`, `under_offer`, `closed`, `expired`, `removed`). New publishers wait for staff review; publishers with a previous live listing, or a verified organization, go live immediately.
- The owner's exact point is private. Public reads and every geographic search use a public point derived from the chosen precision (`exact`, `street` or `area`).
- Hidden or someone else's listings answer 404, not 403.
- Markets are data: which countries are open, which listing kinds they allow and which fields a listing needs come from the `markets` table.
- Status changes write history and an outbox event in the same transaction, ready for search, feed and notification workers.

## Configuration

All settings use the `SPACE_` prefix (see `.env.example`). Staging and production refuse to start with a weak or placeholder `SPACE_JWT_SECRET`.

## Not built yet

Media uploads, messaging, social feed, saved searches, area data, rate limiting, agent verification documents, and the background workers that consume the outbox. These follow the phases in the architecture document.
