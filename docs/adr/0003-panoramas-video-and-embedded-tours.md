# ADR 0003: Panoramas, short videos and embedded tours

Status: proposed. Date: 2026-12-28.

## Context

Clients should be able to explore a space, not only look at flat photos. Building a full 3D capture and viewer is a large project, while agents already use tools such as Matterport, and phones and 360 cameras produce panoramas and short clips.

## Decision

Ship three levels, cheapest first, on the existing upload and worker pipeline:

1. **Embedded tours.** Links from approved providers (a database table, not code). The API validates the host, extracts the id and builds the embed address from the provider's template. Apps render them in sandboxed iframes and derive their iframe allowlist from `/api/v1/tour-providers`.
2. **Native 360 panoramas.** Uploaded as a new media kind, checked for a 2:1 shape, stripped of metadata and stored as three WebP sizes. Hotspots link panoramas of one listing so a client can walk from room to room. Viewers on web and mobile read yaw and pitch values from the API.
3. **Short videos.** A media kind with a duration limit. The worker transcodes to MP4 (H.264 and AAC) with ffmpeg restricted to local files and no network, strips metadata, and produces a poster.

Uploaded 3D models (scans, splats) are deferred until levels 1 and 2 are in use.

## Consequences

- Public files are served from a CDN; originals stay private.
- Video processing is CPU-heavy and belongs on workers scaled by queue depth. Adaptive streaming (HLS) and panorama tiling can replace the single-file outputs later without API changes, because clients read named variants.
- Embedded tours depend on third parties: the listing shows what the provider serves, and providers can be switched off centrally.
- ffmpeg handles untrusted files. It runs without a shell, with a protocol whitelist and timeouts; running workers in a sandboxed container with no network access is recommended.
