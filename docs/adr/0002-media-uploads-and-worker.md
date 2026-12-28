# ADR 0002: Direct-to-storage uploads and an outbox worker

Status: proposed. Date: 2026-12-27.

## Context

Listings need photos. Phones upload large files over unreliable networks, photos can carry GPS coordinates that contradict the location precision an owner chose, and image processing is CPU-heavy. The API already writes an outbox event in the same transaction as each state change.

## Decision

- The API issues short-lived signed upload links; clients upload directly to object storage. The API never receives file bytes.
- Storage keys are chosen by the server. Originals sit under `private/` and are never served; processed variants sit under `public/` and are served from a CDN.
- Processing runs in a separate worker that consumes outbox events (`FOR UPDATE SKIP LOCKED`, per-event transaction, retry counter, parked after a fixed number of attempts). The same worker framework will serve search indexing and notifications.
- Images are re-encoded from pixels, which drops EXIF and other metadata. Only JPEG, PNG and WebP are accepted for now.
- Production and staging must use S3 or an S3-compatible store; the local folder backend is refused there.

## Consequences

- Uploads scale independently of the API, and a slow image never blocks a request.
- Presigned PUT links cannot enforce a maximum size on every S3-compatible store, so the API verifies size and type when the upload is completed and deletes mismatches. A bucket lifecycle rule should expire abandoned `private/` uploads.
- Duplicate detection currently scans stored hashes; it needs an index structure when volume grows.
- Malware scanning is limited to strict decoding for now. A scanner can be added as a step in the handler.
