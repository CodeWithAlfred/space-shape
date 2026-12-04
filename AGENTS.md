# Project Guidance

- Keep the supported-market boundary in the shared `src/lib/market-scope.ts` helper and reuse it across discovery and property lookups so geographic filtering stays consistent.
- Use Google Maps Embed for location previews while listings store neighborhood names rather than verified coordinates, so the app never invents property pin positions.
- Keep public profile, follow, and comment reads on explicitly curated views; direct table reads remain owner/participant-scoped to limit exposed fields without closing public discovery.
- Create listings through the authenticated browser client with the signed-in user's owner ID; the existing row policy authorizes ownership and the database trigger canonicalizes Nairobi location fields.
- Model comment replies with nullable self-referencing parent IDs; validate same-listing ancestry and prevent cycles in a database trigger so all clients preserve thread integrity.