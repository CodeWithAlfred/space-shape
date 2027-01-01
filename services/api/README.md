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
| `space-api worker` | Runs the background worker (`--once` drains pending events and exits) |
| `space-api alerts daily` / `weekly` | Sends saved-search digests; run it from a scheduler (cron or a Kubernetes CronJob) |

## Layout

```
src/space_shape_api/
  config.py db.py security.py errors.py   settings, database, token verification, error format
  modules/reference/   markets, currencies, places
  modules/identity/    profiles, organizations
  modules/listings/    models, lifecycle rules, service, endpoints
  modules/search/      filters, keyset pagination, geographic search
  modules/media/       signed uploads, storage, image, panorama and video processing
  modules/tours/       approved providers and embedded 3D tours and videos
  modules/messaging/   inquiries, conversations, blocks
  modules/notifications/  in-app notifications
  modules/saved_searches/ saved searches, instant alerts and digests
  modules/trust/       reports and the staff review queue
  worker.py            outbox consumer that runs background jobs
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

## Photos, 360 panoramas, videos and tours

Clients never send file bytes to the API. Every file kind follows the same flow:

1. `POST /api/v1/listings/{id}/media/uploads` with file names, types, sizes and a `kind` (`photo`, `floorplan`, `panorama` or `video`) returns one signed upload link per file.
2. The client `PUT`s each file straight to that link (S3 in production, a dev endpoint locally).
3. `POST /api/v1/listings/{id}/media/{media_id}/complete` checks the object exists and matches what was declared, then queues processing.
4. The worker (`space-api worker`) processes it. Originals stay under a private prefix and are never served.

| Kind | What the worker does | Public variants |
| --- | --- | --- |
| `photo`, `floorplan` | Confirms it really is the declared image type, applies camera rotation, re-encodes (dropping all metadata including GPS), stores a perceptual hash | `thumb`, `medium`, `large` WebP |
| `panorama` | Same, plus checks it is a 2:1 equirectangular image | `preview`, `standard`, `high` WebP |
| `video` | Probes with ffprobe, rejects clips that are too long or too large, transcodes to H.264 + AAC MP4 (index first, metadata removed), grabs a poster frame | `720p`, `1080p` (never above the source height), `poster_*` WebP |

Limits are per kind and configurable (`SPACE_MEDIA_MAX_BYTES`, `SPACE_MEDIA_MAX_PER_KIND`, `SPACE_VIDEO_MAX_SECONDS`, and so on). Exact duplicates inside a listing are rejected; near-duplicate images on other listings are flagged for review. HEIC is not accepted yet: convert on the device.

**Walkthroughs.** `PUT /api/v1/listings/{id}/media/{panorama_id}/hotspots` links a panorama to others of the same listing (yaw and pitch in degrees), and `PATCH` on a media item sets a room label and alt text. The public only sees links to panoramas that are ready.

**Embedded 3D tours and hosted videos.** `POST /api/v1/listings/{id}/tours` takes a link from an approved provider (for example Matterport, YouTube or Vimeo). Providers are rows in `tour_providers`, so adding one needs no code. The API accepts only plain https links on an approved host, extracts the tour id, and builds the embed address from the provider's own template, so nothing an agent typed reaches an iframe unchecked. Apps read `GET /api/v1/tour-providers` to build their iframe allowlist (CSP `frame-src`) and should render embeds in sandboxed iframes.

Run the worker next to the API (the `worker` service in `docker-compose.yml`), otherwise files stay in the `uploaded` state. Video processing needs `ffmpeg` on the worker's machine; the Docker image includes it.

## Messaging, notifications, saved searches and reports

- **Inquiries.** `POST /api/v1/listings/{id}/inquiries` starts one thread per person per listing (or adds to it). Only publicly visible listings accept inquiries, and the recipient is always the listing's owner, never something the client names. Threads are read with `/conversations` and `/conversations/{id}/messages`, with unread counts; sending or replying counts as having read the thread.
- **Blocks and limits.** `POST /blocks` stops messages in both directions and the error is identical whoever blocked, so a block cannot be detected. Messages per minute and new conversations per day are limited (`SPACE_MESSAGING_*`).
- **Notifications.** Messages and saved-search matches create rows in `notifications` through the outbox worker. Several messages in one thread share one notification with a count. Push and email delivery are not built yet; they will read the same rows.
- **Saved searches.** `/saved-searches` stores the same filters as `/search/listings`. `instant` searches are checked when a listing is published; `daily` and `weekly` searches are sent by `space-api alerts daily|weekly`. Each listing is announced once per search.
- **Reports.** `POST /reports` (listing, message or user) checks the reporter can see the target. Staff read and resolve them at `/admin/reports`.

## Configuration

All settings use the `SPACE_` prefix (see `.env.example`). Staging and production refuse to start with a weak or placeholder `SPACE_JWT_SECRET`.

## Not built yet

Social feed, area data, push and email delivery, general API rate limiting, agent verification documents, HEIC support, and a search-index worker (the worker framework exists and currently handles media, messages and instant alerts). These follow the phases in the architecture document.
